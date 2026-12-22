"""Canonical parser: student-typed ASCII math -> SymPy.

This module is the single source of truth for how Line Three reads math. The
engine, the data validators and the evaluation harness all import it, so a
string means the same thing everywhere.

Input conventions (see docs/CONTRACT.md):
  * ``^`` is a power, ``**`` also works.
  * Implicit multiplication: ``2x``, ``x sin(x)``, ``(x+1)(x-1)``, ``3(x+2)``.
  * Function application without parentheses for single symbols: ``sin x``.
  * ``e`` is Euler's number, ``pi`` is pi, ``ln`` and ``log`` are natural log,
    ``log10`` is base 10, ``sqrt``, ``abs``, ``exp`` and the usual trig and
    hyperbolic functions are available.
  * ``C`` is reserved for the constant of integration.
  * ``d/dx(...)`` (or ``d/dx[...]``) is an unevaluated derivative with respect
    to the problem variable.
  * ``±`` / ``+-`` are expanded by the equation layer, not here.

Pure Python + SymPy only: this file must run unchanged inside Pyodide.
"""
from __future__ import annotations

import functools
import math
import re
from dataclasses import dataclass
from typing import Optional

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)

C = sp.Symbol("C")

_FUNCS = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "sec": sp.sec, "csc": sp.csc, "cot": sp.cot,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan,
    "asec": sp.asec, "acsc": sp.acsc, "acot": sp.acot,
    "arcsec": sp.asec, "arccsc": sp.acsc, "arccot": sp.acot,
    "asinh": sp.asinh, "acosh": sp.acosh, "atanh": sp.atanh,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "ln": sp.log, "log": sp.log,
    "log10": lambda a: sp.log(a, 10),
    "lgten": lambda a: sp.log(a, 10),   # internal alias used while splitting names
    "sqrt": sp.sqrt, "abs": sp.Abs,
    "Derivative": sp.Derivative,
}

_CONSTS = {"e": sp.E, "E": sp.E, "pi": sp.pi, "C": C}

_UNICODE = {
    "−": "-",   # minus sign
    "–": "-",   # en dash
    "—": "-",   # em dash
    "×": "*",   # multiplication sign
    "·": "*",   # middle dot
    "⋅": "*",   # dot operator
    "÷": "/",   # division sign
    "π": "pi",  # greek pi
    "√": "sqrt",
    "²": "^2",
    "³": "^3",
}

_ALLOWED = re.compile(r"^[0-9A-Za-z_+\-*/^().,\[\]\s=<>!']*$")


class ParseError(ValueError):
    """Raised when a student string cannot be read as math."""


@dataclass(frozen=True)
class Parsed:
    expr: sp.Expr
    latex: str


def _bars_to_abs(s: str) -> str:
    """Read |u| as abs(u): bars are paired left to right (no nesting)."""
    if "|" not in s or s.count("|") % 2:
        return s
    out, open_ = [], False
    for ch in s:
        if ch == "|":
            out.append(" abs(" if not open_ else ")")
            open_ = not open_
        else:
            out.append(ch)
    return "".join(out)


_SUP = {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9", "⁻": "-"}
_SUP_RUN = re.compile("[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+")
_SQRT_ARG = re.compile(r"√\s*(\d+(?:\.\d+)?|[A-Za-z]+(?![A-Za-z(]))")


def _unicode_math(s: str) -> str:
    """Phone keyboards: x² -> x^2, x²³ -> x^(23), x⁻¹ -> x^(-1), √(x) -> sqrt(x), √5 -> sqrt(5)."""
    def sup(m):
        digits = "".join(_SUP[c] for c in m.group(0))
        return "^" + (digits if re.fullmatch(r"\d", digits) else f"({digits})")
    s = _SUP_RUN.sub(sup, s)
    s = _SQRT_ARG.sub(lambda m: f"sqrt({m.group(1)})", s)
    return s


def normalize(text: str) -> str:
    """Normalize unicode and whitespace; keep the string otherwise intact."""
    s = _unicode_math(text.strip())
    for k, v in _UNICODE.items():
        s = s.replace(k, v)
    s = _bars_to_abs(s)
    s = s.replace("[", "(").replace("]", ")")
    s = re.sub(r"\s+", " ", s)
    return s


_LEAD_WORDS = re.compile(
    r"^\s*(?:(?:final\s+answer|answer|ans|solution)\s*:|(?:so|thus|hence|therefore|then)\b[\s,:]*|=>|⇒|→|->|∴)\s*",
    re.IGNORECASE,
)


def _brace_arg(s: str, i: int):
    """s[i] should open a {group} (spaces before it are skipped). Returns (content, end) or None."""
    while i < len(s) and s[i] == " ":
        i += 1
    if i >= len(s) or s[i] != "{":
        return None
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    return None


def _latex_commands(s: str, name: str, nargs: int, build) -> str:
    """Replace every \\name{a}{b} (nargs groups) with build(a, b); stops at the first malformed one."""
    pat = re.compile(r"\\" + name + r"(?![A-Za-z])")
    for _ in range(50):
        m = pat.search(s)
        if not m:
            return s
        args, j = [], m.end()
        for _ in range(nargs):
            g = _brace_arg(s, j)
            if g is None:
                return s
            args.append(g[0])
            j = g[1]
        s = s[:m.start()] + build(*args) + s[j:]
    return s


_LATEX_NAMES = r"arcsin|arccos|arctan|sinh|cosh|tanh|sin|cos|tan|sec|csc|cot|ln|log|exp"


def latex_to_plain(text: str) -> str:
    """Read LaTeX that a student pasted (often from a chat model): \\frac{x^2}{2} + C,
    \\sqrt{x}, 3x^{2}, \\sin x, \\cdot, \\left( ... \\right), \\int ... \\, dx, x \\in \\{2, -2\\}, $...$.
    Text without LaTeX marks comes back unchanged. Commands it does not know keep their
    backslash, so the line is still reported as unreadable."""
    s = str(text)
    if "\\" not in s and "^{" not in s and "$" not in s:
        return s
    s = re.sub(r"\$+|\\[()\[\]]", " ", s)
    s = re.sub(r"\\(?:left|right|big|Big|bigg|Bigg)(?![A-Za-z])\s*", "", s)
    s = re.sub(r"\\(?:,|;|:|!|quad\b|qquad\b|displaystyle\b)", " ", s)
    s = re.sub(r"\\(?:text|mathrm|operatorname|textrm|mathit)\s*\{([^{}]*)\}", r" \1 ", s)
    s = re.sub(r"\\[dt]?frac\s*\{\s*d\s*\}\s*\{\s*d\s*([A-Za-z])\s*\}", r" d/d\1 ", s)
    s = re.sub(r"\\[dt]?frac\s*\{\s*d\s*([A-Za-z])\s*\}\s*\{\s*d\s*([A-Za-z])\s*\}", r" d\1/d\2 ", s)
    for name in ("dfrac", "tfrac", "frac"):
        s = _latex_commands(s, name, 2, lambda a, b: f"(({a})/({b}))")
    s = re.sub(r"\\sqrt\s*\[([^\]]*)\]\s*\{([^{}]*)\}", r"((\2)^(1/(\1)))", s)
    s = _latex_commands(s, "sqrt", 1, lambda a: f"sqrt({a})")
    s = re.sub(r"\\(?:cdot|times|ast)(?![A-Za-z])", "*", s)
    s = re.sub(r"\\div(?![A-Za-z])", "/", s)
    s = re.sub(r"\\(?:pm)(?![A-Za-z])", "±", s)
    s = re.sub(r"\\pi(?![A-Za-z])", "pi", s)
    s = re.sub(r"\\int(?![A-Za-z])", "∫", s)
    s = re.sub(r"\\in(?![A-Za-z])", "∈", s)
    s = re.sub(r"\\(?:emptyset|varnothing)(?![A-Za-z])", "∅", s)
    s = re.sub(r"\\(?:lvert|rvert|vert|mid)(?![A-Za-z])", "|", s)
    # \tan^{-1} x is arctan x (as chat models write it), not 1/tan x
    s = re.sub(r"\\(sin|cos|tan|sec|csc|cot)\s*\^\s*\{\s*-\s*1\s*\}", r" arc\1 ", s)
    s = re.sub(r"\\(sinh|cosh|tanh)\s*\^\s*\{\s*-\s*1\s*\}", r" a\1 ", s)
    s = re.sub(r"\\(%s)(?![A-Za-z])" % _LATEX_NAMES, r" \1 ", s)
    # literal set braces survive (\\{2, -2\\}, or a list after ∈, = or a colon); grouping braces become brackets
    s = s.replace("\\{", "\x00").replace("\\}", "\x01")
    s = re.sub(r"(^|∈|=|:)\s*\{([^{}]*[,;][^{}]*|\s*)\}", lambda m: f"{m.group(1)} \x00{m.group(2)}\x01", s)
    s = s.replace("{", "(").replace("}", ")")
    s = s.replace("\x00", "{").replace("\x01", "}")
    return re.sub(r"\s+", " ", s).strip()


def clean_line(text: str) -> str:
    """Drop words and marks a student may type around the math on a solution line: a leading
    ``Answer:``, ``so``, ``therefore``, ``=>`` or ``∴`` and a sentence-ending period. LaTeX is
    read as well (see latex_to_plain).

    Only for student lines and the line preview. The spoiler guard reads model replies with its
    own extraction and does not use this."""
    s = latex_to_plain(str(text))
    for _ in range(3):
        t = _LEAD_WORDS.sub("", s, count=1)
        if t == s:
            break
        s = t
    s = s.rstrip()
    if s.endswith(".") and not s.endswith(".."):
        s = s[:-1].rstrip()
    return s


def _find_matching(s: str, open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(s)):
        if s[i] == "(":
            depth += 1
        elif s[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    raise ParseError("The brackets do not match. Check that every ( has a closing ), for example (x + 1)^2.")


def rewrite_derivatives(s: str, var: str = "x") -> str:
    """Turn ``d/dx(inner)`` into ``Derivative((inner), x)``; nested calls work."""
    pat = re.compile(r"d\s*/\s*d\s*" + re.escape(var) + r"\s*\(")
    while True:
        m = pat.search(s)
        if not m:
            return s
        open_idx = m.end() - 1
        close_idx = _find_matching(s, open_idx)
        inner = s[open_idx + 1:close_idx]
        s = s[:m.start()] + f"Derivative(({inner}), {var})" + s[close_idx + 1:]


_INT_SIGN = re.compile(r"∫|(?<![A-Za-z])(?:integral\s+of|integral|int)(?![A-Za-z])", re.IGNORECASE)


def rewrite_integrals(s: str, var: str = "x") -> str:
    """Turn ``∫ f dx`` (also ``int f dx``, ``integral of f dx``) into ``Integral((f), x)``.

    Lets a line in the middle of integration by parts keep an integral that is still to be
    worked out, for example ``x e^x - ∫ e^x dx``. The innermost integral is rewritten first."""
    end = re.compile(r"d\s*" + re.escape(var) + r"(?![A-Za-z0-9_])")
    signs = list(_INT_SIGN.finditer(s))
    if len(signs) > 10:
        raise ParseError("This line has too many integral signs for me to read.")
    # last sign first: each rewrite only changes text after it, so earlier matches stay valid
    # and the inserted name "Integral" is never read as a new sign
    for m in reversed(signs):
        rest = s[m.end():]
        e = end.search(rest)
        if e is None:
            raise ParseError(f"An integral needs d{var} at the end, for example ∫ e^{var} d{var}.")
        inner = rest[:e.start()].strip()
        if not inner:
            raise ParseError(f"There is nothing between ∫ and d{var}. Write what is integrated, for example ∫ e^{var} d{var}.")
        if inner.count("(") != inner.count(")"):
            raise ParseError("The brackets do not match. Check that every ( has a closing ), for example (x + 1)^2.")
        s = s[:m.start()] + f" Integral(({inner}), {var}) " + rest[e.end():]
    return s


_POW_FUNC = re.compile(r"\b(sin|cos|tan|sec|csc|cot|sinh|cosh|tanh|ln|log)\s*\^\s*(\(?-?\d+\)?)\s*\(")


def rewrite_function_powers(s: str) -> str:
    """Turn textbook ``sin^2(x)`` into ``(sin(x))^2``."""
    while True:
        m = _POW_FUNC.search(s)
        if not m:
            return s
        open_idx = m.end() - 1
        close_idx = _find_matching(s, open_idx)
        name, power = m.group(1), m.group(2)
        inner = s[open_idx + 1:close_idx]
        s = s[:m.start()] + f"({name}({inner}))^{power}" + s[close_idx + 1:]


_TOK = re.compile(r"\d+\.?\d*|\.\d+|[A-Za-z]+|\S")
_NOT_FUNCS = {"Derivative"}


def _segment_run(run: str, names: set) -> Optional[list]:
    """Split a run of letters into known names (longest match first, with backtracking)."""
    by_len = sorted(names, key=lambda n: -len(n))
    memo: dict = {}

    def go(i: int):
        if i == len(run):
            return []
        if i in memo:
            return memo[i]
        res = None
        for n in by_len:
            if run.startswith(n, i):
                rest = go(i + len(n))
                if rest is not None:
                    res = [n] + rest
                    break
        memo[i] = res
        return res

    return go(0)


def _group_end(toks: list, i: int) -> int:
    depth = 0
    for j in range(i, len(toks)):
        if toks[j] == "(":
            depth += 1
        elif toks[j] == ")":
            depth -= 1
            if depth == 0:
                return j
    raise ParseError("The brackets do not match. Check that every ( has a closing ), for example (x + 1)^2.")


def _is_num(t: str) -> bool:
    return bool(t) and (t[0].isdigit() or (t[0] == "." and len(t) > 1))


def _exponent(toks: list, i: int, var: str):
    """Parse the exponent after '^' at toks[i]; returns (text, next_index)."""
    if i >= len(toks):
        raise ParseError("There is nothing after the ^ sign. Write the power, for example x^2.")
    if toks[i] == "(":
        j = _group_end(toks, i)
        return "(" + _apply(toks[i + 1:j], var) + ")", j + 1
    sign = ""
    if toks[i] in ("-", "+"):
        sign, i = toks[i], i + 1
        if i >= len(toks):
            raise ParseError("There is nothing after the ^ sign. Write the power, for example x^2.")
    t = toks[i]
    if _is_num(t) or t == var or t in ("pi", "e", "E", "C"):
        return sign + t, i + 1
    raise ParseError("I could not read the exponent. Try x^2 or x^(n+1).")


def _bare_argument(toks: list, i: int, var: str, funcs: set):
    """Argument of a function written without brackets: 2x, 3x^2, x, pi ... (no + or -)."""
    parts: list = []
    first = True
    while i < len(toks):
        t = toks[i]
        if (first and _is_num(t)) or t == var or t in ("pi", "e", "E", "C"):
            parts.append(t)
            i += 1
            if i < len(toks) and toks[i] == "^":
                ex, i = _exponent(toks, i + 1, var)
                parts.append("^" + ex)
            first = False
        else:
            break
    if not parts and i < len(toks) and toks[i] in funcs:
        text, i = _function_app(toks, i, var, funcs)
        parts.append(text)
    return " ".join(parts), i


def _function_app(toks: list, i: int, var: str, funcs: set):
    name = toks[i]
    i += 1
    power = None
    if i < len(toks) and toks[i] == "^":
        power, i = _exponent(toks, i + 1, var)
    if i < len(toks) and toks[i] == "(":
        j = _group_end(toks, i)
        arg = _apply(toks[i + 1:j], var)
        i = j + 1
    else:
        arg, i = _bare_argument(toks, i, var, funcs)
        if not arg:
            raise ParseError(f"The function {name} needs an argument, for example {name}(x).")
    text = f"{name}({arg})"
    if power is not None:
        text = f"({text})^{power}"
    return text, i


def _apply(toks: list, var: str) -> str:
    funcs = (set(_FUNCS) - _NOT_FUNCS) | set()
    parts, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t in funcs:
            text, i = _function_app(toks, i, var, funcs)
            parts.append(text)
        else:
            parts.append(t)
            i += 1
    return " ".join(parts)


def resolve_names(s: str, var: str = "x", extra_names: tuple = ()) -> str:
    """Split letter runs into known names and give bare function names their argument.

    Conventions: ``6xcos(3x^2)`` is ``6 x cos(3x^2)``; ``sinx`` is ``sin(x)``;
    ``sin2x`` and ``sin 2x`` are ``sin(2x)``; ``sin3x^2`` is ``sin(3x^2)``; a bare
    function name takes the number/variable/power run right after it and stops at
    ``+``, ``-``, ``*``, ``/`` or the next function (``sin x cos x`` is ``sin(x) cos(x)``).
    Unknown words raise ParseError instead of being read as products of letters.
    """
    s = s.replace("log10", "lgten")
    names = set(_FUNCS) | set(_CONSTS) | {var} | set(extra_names)
    names.discard("log10")
    out: list = []
    for t in _TOK.findall(s):
        if t[0].isalpha():
            seg = _segment_run(t, names)
            if seg is None and t.lower() != t:
                seg = _segment_run(t.lower(), names)
            if seg is None:
                if len(t) == 1:
                    raise ParseError(f"This problem only uses the variable {var}, not '{t}'.")
                raise ParseError(f"I don't recognize '{t}'. Use {var} as the variable.")
            out.extend(seg)
        else:
            out.append(t)
    return _apply(out, var)


def symbol_table(var: str = "x", allow_integrals: bool = False) -> dict:
    table = dict(_FUNCS)
    table.update(_CONSTS)
    table[var] = sp.Symbol(var)
    if allow_integrals:
        table["Integral"] = sp.Integral
    return table


# Limits that keep one line from running for minutes. SymPy works out a number to a number exactly,
# so 9^9^9 would have 370 million digits, and 99999999! is just as hopeless.
MAX_DIGITS = 4_000        # digits in an exact number a line may produce (Python prints at most 4300)
MAX_POWER = 500           # whole-number power of a sum, product or function, e.g. (x + 1)^500
MAX_POWER_VAR = 10_000    # power of the variable alone, e.g. x^10000
MAX_FACTORIAL = 1_000

_TOO_BIG = "This number is too big for me to work with. Try smaller numbers, for example 2^10."
_TOO_HIGH = "This power is too high for me to work with. Try a smaller power, for example (x + 1)^5."
_FACT_LIT = re.compile(r"(\d+)\s*!(?!=)")
_GROUP_FACT = re.compile(r"\)\s*!(?!=)")


def _nested_factorial_too_big(s: str, var: str, allow_integrals: bool) -> bool:
    """(7!)! or ((4!)!)!: the parser computes factorials of factorials itself, even unevaluated, so
    check_size never sees them. For a factorial of a bracket that holds another factorial, the inside
    is read on its own first and must stay under MAX_FACTORIAL, so (3!)! = 720 and (3! + 1)! still
    work. Brackets are met innermost first, so an inside read here never holds a refused one."""
    for m in _GROUP_FACT.finditer(s):
        depth, j = 0, m.start()
        while j >= 0:
            if s[j] == ")":
                depth += 1
            elif s[j] == "(":
                depth -= 1
                if depth == 0:
                    break
            j -= 1
        inner = s[j + 1:m.start()]
        if "!" not in inner.replace("!=", ""):
            continue
        try:
            tree = _parse_unevaluated(inner, var, allow_integrals)
        except Exception:
            continue  # the parse of the whole line reports it
        d = _digits(tree)
        if d is not None and _size_bound(tree, d) > MAX_FACTORIAL:
            return True
    return False
_MAY_GROW = re.compile(r"\^|\*\*|!")


def _digits(e: sp.Basic) -> Optional[float]:
    """Rough number of decimal digits of the exact number e stands for (numerator plus denominator),
    read from an unevaluated parse. None when e is not built from whole numbers and fractions with
    powers, products and sums (a decimal, pi or the variable); inf when it is far too large."""
    if e.is_Rational:
        p, q = abs(int(e.p)), int(e.q)
        return (math.log10(p) if p else 0.0) + math.log10(q)
    if e.is_Pow:
        db, de = _digits(e.base), _digits(e.exp)
        if db is None or de is None:
            return None
        return 0.0 if db == 0 else db * _size_bound(e.exp, de)
    if e.is_Mul or e.is_Add:
        total = 0.0
        for a in e.args:
            d = _digits(a)
            if d is None:
                return None
            total += d
        return total
    if isinstance(e, (sp.factorial, sp.factorial2)):
        # (10!)! or x^(10!): the size of a factorial of a known number, so nested ones are caught too
        d = _digits(e.args[0])
        if d is None:
            return None
        n = _size_bound(e.args[0], d)
        if n > MAX_FACTORIAL:
            return math.inf
        return math.lgamma(n + 1) / math.log(10) if n >= 1 else 0.0
    return None


def _size_bound(x: sp.Basic, digits: float) -> float:
    """Upper bound for |x| when x has the given _digits."""
    if x.is_Rational:
        try:
            return abs(float(x))
        except OverflowError:
            return math.inf
    return math.inf if digits > 300 else 10.0 ** digits


def check_size(e: sp.Basic, outer: float = 1.0) -> None:
    """Raise ParseError if evaluating the unevaluated parse e would build a huge number or power."""
    if e.is_Atom:
        return
    if e.is_Pow:
        de = _digits(e.exp)
        if de is not None:
            n = _size_bound(e.exp, de)
            db = _digits(e.base)
            if db is not None:
                if db and db * n > MAX_DIGITS:
                    raise ParseError(_TOO_BIG)
            elif outer * n > (MAX_POWER_VAR if e.base.is_Symbol else MAX_POWER):
                raise ParseError(_TOO_HIGH)
            check_size(e.base, outer * max(n, 1.0))
            check_size(e.exp)
            return
    if isinstance(e, (sp.factorial, sp.factorial2)):
        d = _digits(e.args[0])
        if d is not None and _size_bound(e.args[0], d) > MAX_FACTORIAL:
            raise ParseError(_TOO_BIG)
    for a in e.args:
        check_size(a, outer if (e.is_Mul or e.is_Add) else 1.0)


@functools.lru_cache(maxsize=256)
def _parse_unevaluated(s: str, var: str, allow_integrals: bool) -> sp.Basic:
    return parse_expr(s, local_dict=symbol_table(var, allow_integrals), transformations=TRANSFORMS, evaluate=False)


def parse_math(text: str, var: str = "x", evaluate_derivatives: bool = False,
               evaluate: bool = True, allow_integrals: bool = False) -> sp.Expr:
    """Parse one expression (no ``=``). Raises ParseError on failure.

    ``evaluate=False`` keeps the student's written form (``3(x+2)`` stays a
    product) which matters for form checks such as "is this expanded?" and for
    faithful LaTeX previews. Use ``evaluate=True`` (default) for equivalence.

    ``allow_integrals=True`` also reads ``∫ f dx`` as an unevaluated integral. Only student
    lines of integral problems and the line preview use it; the spoiler guard does not.
    """
    if text is None or not str(text).strip():
        raise ParseError("This line is empty. Type an expression, for example 2x + 1.")
    s = normalize(str(text))
    if "=" in s:
        raise ParseError("There is an equals sign in the middle of an expression. Use one expression per line, for example 2x + 1.")
    if allow_integrals:
        s = rewrite_integrals(rewrite_derivatives(s, var), var)
    if not _ALLOWED.match(s):
        raise ParseError("This line has a character I cannot read. Use digits, letters, + - * / ^ and brackets, for example 3(x + 2).")
    if s.count("(") != s.count(")"):
        raise ParseError("The brackets do not match. Check that every ( has a closing ), for example (x + 1)^2.")
    s = rewrite_function_powers(s)
    s = rewrite_derivatives(s, var)
    s = resolve_names(s, var, ("Integral",) if allow_integrals else ())
    for m in _FACT_LIT.finditer(s):
        if len(m.group(1)) > 6 or int(m.group(1)) > MAX_FACTORIAL:
            raise ParseError(_TOO_BIG)
    if _nested_factorial_too_big(s, var, allow_integrals):
        raise ParseError(_TOO_BIG)
    grow = _MAY_GROW.search(s) is not None
    try:
        if evaluate:
            if grow:
                # look at the written form first: evaluating it is what could take forever
                try:
                    tree = _parse_unevaluated(s, var, allow_integrals)
                except Exception:
                    tree = None
                if tree is not None:
                    check_size(tree)
            expr = parse_expr(s, local_dict=symbol_table(var, allow_integrals), transformations=TRANSFORMS, evaluate=True)
        else:
            expr = _parse_unevaluated(s, var, allow_integrals)
            if grow:
                check_size(expr)
    except ParseError:
        raise
    except Exception as exc:  # SymPy raises many types (SyntaxError, TokenError, TypeError...)
        raise ParseError(f"I could not read '{text}'. Check the brackets and operators, for example 3(x + 2)^2.") from exc
    if not isinstance(expr, sp.Basic):
        raise ParseError(f"I could not read '{text}'. Check the brackets and operators, for example 3(x + 2)^2.")
    if evaluate_derivatives:
        expr = expr.doit()
    return expr


def parse_equation(text: str, var: str = "x", evaluate: bool = True, allow_integrals: bool = False) -> sp.Eq:
    """Parse ``lhs = rhs`` into an unevaluated Eq. Raises ParseError."""
    s = normalize(str(text))
    if s.count("=") != 1:
        raise ParseError("An equation needs exactly one equals sign, for example 2x + 1 = 7.")
    lhs, rhs = s.split("=")
    return sp.Eq(parse_math(lhs, var, evaluate=evaluate, allow_integrals=allow_integrals),
                 parse_math(rhs, var, evaluate=evaluate, allow_integrals=allow_integrals),
                 evaluate=False)


def _drop_unit_factors(e: sp.Basic) -> sp.Basic:
    """Remove the factor 1 that an unevaluated parse leaves in ``1/2`` (prints as ``1 \\cdot \\frac{1}{2}``)."""
    if e.is_Atom or not e.args:
        return e
    args = [_drop_unit_factors(a) for a in e.args]
    if isinstance(e, sp.Mul):
        kept = [a for a in args if a != 1]
        if len(kept) == 1:
            return kept[0]
        if kept and len(kept) != len(args):
            return sp.Mul(*kept, evaluate=False)
    try:
        return e.func(*args, evaluate=False) if isinstance(e, (sp.Add, sp.Mul, sp.Pow)) else e.func(*args)
    except Exception:
        return e


def to_latex(expr: sp.Basic) -> str:
    try:
        return sp.latex(_drop_unit_factors(expr), order="none")
    except Exception:
        return str(expr)


def try_parse(text: str, var: str = "x") -> Optional[Parsed]:
    try:
        e = parse_equation(text, var) if "=" in normalize(text) else parse_math(text, var)
    except ParseError:
        return None
    return Parsed(e, to_latex(e))
