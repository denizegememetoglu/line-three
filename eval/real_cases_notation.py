"""Notation-focused extension of the hand-written realistic set ("rn-" ids, "set": "notation").

Every attempt below is written by hand in messy-but-valid student notation (no-space products such as
6xcos(3x^2) and 2sinxcosx, "sinx"/"lnx"/"sqrtx" without parentheses, "f'(x) =", "y' =", "dy/dx =" prefixes,
superscript squares, root sign, "x = -3, 2", "x = +-3", unicode minus, "ln|x|", lowercase "c", unnecessary
but valid steps, valid steps in an unusual order) plus wrong attempts typed in the same style.

Ground truth is verified here with SymPy through a small tokenizer of our own that does not use the engine
and does not use mlib. The canonical parser (line_three_engine.parse) is only used as a *second opinion*: when it
rejects or misreads a line that our reading says is valid, the case is kept unchanged and a note
"parser may misread ..." is recorded, because finding those lines is the point of this set.

Used by build_real_cases.py (which calls build()); can also be run directly for a self-check.
"""
from __future__ import annotations

import re
import sys
import warnings
from pathlib import Path

import numpy as np
import sympy as sp

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "engine"))
from line_three_engine.parse import parse_math as _engine_parse  # noqa: E402  (second opinion only)

X = sp.Symbol("x")
CC = sp.Symbol("C")

# ====================================================================== data
CASES: list[dict] = []


def C(pid, steps, note=""):
    CASES.append(dict(problem_id=pid, kind="correct", steps=steps, idx=None, type=None, alt=[], note=note))


def W(pid, steps, idx, typ, note="", alt=()):
    CASES.append(dict(problem_id=pid, kind="error", steps=steps, idx=idx, type=typ, alt=list(alt), note=note))


def I(pid, steps, note=""):
    CASES.append(dict(problem_id=pid, kind="incomplete", steps=steps, idx=None, type=None, alt=[], note=note))


# ---- correct, messy notation -------------------------------------------------------------
C("deriv-chain-02", ["6xcos(3x^2)"], "no spaces between 6, x and cos")
C("deriv-chain-02", ["f'(x) = 6x cos(3x²)"], "f'(x) prefix and superscript 2")
C("deriv-chain-02", ["y' = cos(3x^2)*6x"], "y' prefix, product in the other order")
C("deriv-chain-02", ["dy/dx = 6x·cos(3x²)"], "dy/dx prefix, middle dot")
C("deriv-combo-02", ["cosxcos2x - 2sinxsin2x"], "no parentheses and no spaces at all")
C("deriv-combo-02", ["cosx cos2x - 2 sinx sin2x"], "arguments without parentheses")
C("deriv-product-02", ["lnx + 1"], "ln x without parentheses or space")
C("deriv-product-02", ["1*lnx + x*1/x", "lnx + 1"], "x*1/x written left to right")
C("deriv-product-01", ["2xsinx + x²cosx"], "no-space product rule result")
C("deriv-product-01", ["f'(x) = 2x sin x + x^2 cos x"], "f'(x) prefix, sin x without brackets")
C("deriv-product-01", ["d/dx(x²sinx)", "2xsinx + x²cosx"], "restated the problem as d/dx first (unnecessary step)")
C("deriv-quotient-02", ["(xcosx - sinx)/x²"], "no spaces, superscript denominator")
C("deriv-quotient-02", ["y' = (x cos x - sin x)/x^2"], "y' prefix")
C("deriv-chain-03", ["1/(x²+1)·2x", "2x/(x²+1)"], "middle dot, superscripts")
C("deriv-power-02", ["12x³ - 1/x²"], "superscript 2 and 3")
C("deriv-power-02", ["12x^3 - x^-2"], "negative exponent without brackets")
C("deriv-exp-01", ["f'(x)=10e^(2x)"], "prefix with no spaces")
C("deriv-trig-01", ["4sec²(4x)"], "sec squared with superscript, no space")
C("deriv-trig-01", ["4/cos²(4x)"], "1/cos^2 instead of sec^2")
C("deriv-chain-01", ["dy/dx = 10(2x+1)^4"], "dy/dx prefix")
C("deriv-power-01", ["d/dx(x^5 - 3x^2 + 4x)", "5x^4 - 6x + 4"], "restated as d/dx first, then straight to the answer")
C("deriv-quotient-01", ["(1-x²)/(1+x²)²"], "denominator written as 1+x^2, superscripts")
C("int-trig-01", ["-cosx - 2sinx + C"], "no spaces, no brackets")
C("int-log-01", ["3lnx + x² + C"], "ln x without brackets, superscript")
C("int-log-01", ["3ln|x| + x^2 + C"], "absolute value bars (the textbook form)")
C("int-exp-01", ["(4/3)e^(3x) + c"], "lowercase c as the constant")
C("int-power-02", ["x^4/4 - x^-1 + C"], "negative exponent without brackets")
C("int-usub-02", ["(x²+1)^4/8 + C"], "superscript inside the base")
C("int-power-01", ["6x^3/3 - 4x^2/2 + 5x + C", "2x^3 - 2x^2 + 5x + C", "2x^3 - 2x^2 + 5x + C"], "last line repeated (unnecessary step)")
C("eq-quad-05", ["x² = 9", "x = ±3"], "superscript, plus-minus sign")
C("eq-quad-05", ["x^2 = 9", "x = +-3"], "ASCII plus-minus")
C("eq-quad-01", ["(x-2)(x-3)=0", "x = 3, 2"], "roots listed in the other order, comma separated")
C("eq-quad-03", ["(2x-1)(x+2)=0", "x = -2, 1/2"], "bare comma list")
C("eq-quad-04", ["x = (4 ± √20)/2", "x = 2 ± √5"], "root sign without brackets around nothing, plus-minus")
C("eq-quad-06", ["x(x²-4)=0", "x(x-2)(x+2)=0", "x = 0, ±2"], "mixed list with a plus-minus entry")
C("eq-quad-02", ["x(x-5)=0", "x = 0, 5"], "skipped the expanded line")
C("eq-radical-01", ["√(x+2) = x", "x+2 = x²", "(x-2)(x+1) = 0", "x = 2 or x = -1", "x = 2"],
  "keeps the extraneous root in a middle line and rejects it on the last line")
C("eq-linear-03", ["x/2 + x/3 = 5", "5x/6 = 5", "x = 6"], "restated the equation first")
C("eq-linear-04", ["(2x-1)/3 = x/2 + 1", "2x - 1 = 3x/2 + 3", "x = 8"], "multiplied by 3 only, a different valid route")
C("alg-simplify-04", ["1/x + 1/(x+1)", "(x+1+x)/(x(x+1))", "(2x+1)/(x(x+1))"], "restated the problem as the first line")
C("alg-simplify-01", ["(x²-9)/(x-3)", "(x-3)(x+3)/(x-3)", "x+3"], "restatement with superscript")
C("alg-simplify-03", ["x²·x³/x^4", "x^5/x^4", "x"], "middle dot and superscripts")
C("alg-expand-02", ["(x+3)²", "x² + 6x + 9"], "restated with superscript")
C("alg-expand-04", ["2x·x² − 2x·3x + 2x·4", "2x³ − 6x² + 8x"], "unicode minus and superscripts")
C("alg-factor-01", ["(x+7)(x-7)"], "factors in the other order")
C("alg-factor-04", ["(x - 3)(2x + 1)"], "factors in the other order")

# ---- wrong, same notation ------------------------------------------------------------------
W("deriv-chain-02", ["cos(3x²)"], 0, "missing_chain_rule", "dropped the inner derivative, superscript")
W("deriv-chain-02", ["3xcos(3x^2)"], 0, "power_rule_error", "derivative of 3x^2 written as 3x")
W("deriv-chain-02", ["f'(x) = 6x sin(3x²)"], 0, "trig_derivative_error", "derivative of sin written as sin")
W("deriv-chain-02", ["y' = cos(3x^2)"], 0, "missing_chain_rule", "y' prefix, no chain factor")
W("deriv-combo-02", ["cosxcos2x - sinxsin2x"], 0, "missing_chain_rule", "forgot the factor 2 from cos(2x)")
W("deriv-combo-02", ["cosx(-2sin2x)"], 0, "product_rule_error", "product of the two derivatives")
W("deriv-product-02", ["lnx + x"], 0, "exp_log_error", "derivative of ln x written as 1")
W("deriv-product-02", ["1/x"], 0, "product_rule_error", "product of the derivatives")
W("deriv-product-01", ["2xcosx"], 0, "product_rule_error", "product of the derivatives")
W("deriv-product-01", ["2xsinx - x²cosx"], 0, "sign_error", "minus between the two product-rule terms", ["product_rule_error"])
W("deriv-quotient-02", ["(sinx - xcosx)/x²"], 0, "quotient_rule_error", "numerator in the wrong order")
W("deriv-quotient-02", ["y' = (xcosx - sinx)/x"], 0, "quotient_rule_error", "denominator not squared")
W("deriv-quotient-01", ["dy/dx = (x·2x - (x²+1))/(x²+1)²"], 0, "quotient_rule_error", "numerator in the wrong order")
W("deriv-chain-03", ["dy/dx = 1/(x²+1)"], 0, "missing_chain_rule", "no factor 2x", ["exp_log_error"])
W("deriv-chain-01", ["f'(x) = 5(2x+1)^4"], 0, "missing_chain_rule", "no factor 2")
W("deriv-exp-01", ["y' = 5e^(2x)"], 0, "missing_chain_rule", "no factor 2", ["exp_log_error"])
W("deriv-trig-01", ["sec²(4x)"], 0, "missing_chain_rule", "no factor 4")
W("deriv-trig-01", ["4sec(4x)tan(4x)"], 0, "trig_derivative_error", "derivative of tan written as sec tan")
W("deriv-power-02", ["12x³ + 1/x²"], 0, "sign_error", "lost the minus of the negative power", ["power_rule_error"])
W("deriv-power-01", ["f'(x) = 5x^4 - 6x^2 + 4x"], 0, "power_rule_error", "exponent not lowered")
W("int-log-01", ["3lnx + 2x² + C"], 0, "integration_error", "forgot to divide 2x by 2")
W("int-log-01", ["3ln|x| + x^2/2 + C"], 0, "integration_error", "x^2/2 for the integral of 2x")
W("int-trig-01", ["cosx - 2sinx + C"], 0, "integration_error", "integral of sin written as +cos", ["sign_error"])
W("int-exp-01", ["4e^(3x) + c"], 0, "integration_error", "forgot to divide by 3, lowercase c")
W("int-power-01", ["6x³ - 4x² + 5x + C"], 0, "integration_error", "forgot to divide by the new exponent")
W("int-usub-02", ["(x²+1)^4/4 + C"], 0, "integration_error", "forgot the 1/2 from du")
W("eq-quad-05", ["x² = 9", "x = 3"], 1, "lost_solution", "only the positive root")
W("eq-quad-02", ["x² = 5x", "x = 5"], 1, "lost_solution", "divided both sides by x")
W("eq-quad-06", ["x(x²-4) = 0", "x = 0, 2"], 1, "lost_solution", "dropped -2", ["dropped_term"])
W("eq-radical-01", ["√(x+2) = x", "x+2 = x²", "(x-2)(x+1) = 0", "x = 2, -1"], 3, "extraneous_solution",
  "kept x = -1 without checking")
W("eq-radical-01", ["x+2 = x²", "x²-x-2 = 0", "x = 2 or x = -1"], 2, "extraneous_solution", "kept x = -1 without checking")
W("eq-quad-04", ["x = (4 ± √(16-4))/2"], 0, "sign_error", "discriminant 16 - 4*(-1)*... sign of the last term")
W("eq-quad-03", ["(2x+1)(x-2) = 0", "x = -1/2, 2"], 0, "sign_error", "signs swapped in both factors")
W("alg-expand-02", ["x²+9"], 0, "distribution_error", "squared each term of the bracket", ["exponent_rule_error"])
W("alg-simplify-03", ["x²·x³/x^4", "x^6/x^4", "x²"], 1, "exponent_rule_error", "multiplied the exponents")
W("alg-simplify-06", ["4x³/(2x) - 2x²/(2x)", "2x³ - x²"], 1, "exponent_rule_error", "did not lower the exponent")
W("alg-factor-02", ["(2x−5)(2x−5)"], 0, "sign_error", "unicode minus, both factors minus")
W("alg-expand-04", ["2x·x² − 2x·3x + 2x·4", "2x² − 6x² + 8x"], 1, "exponent_rule_error", "x times x^2 written as x^2")
W("alg-simplify-04", ["2/(2x+1)"], 0, "fraction_error", "added numerators and denominators")
W("eq-linear-02", ["2x−6 = x+4", "x = −2"], 1, "sign_error", "moved -6 to the wrong side with the wrong sign", ["invalid_equation_step"])

# ---- incomplete, same notation --------------------------------------------------------------
I("deriv-chain-02", ["y' = cos(3x²)·d/dx(3x²)"], "prefix and unevaluated derivative")
I("deriv-product-01", ["d/dx(x²)sinx + x²d/dx(sinx)"], "no-space product rule setup")
I("deriv-quotient-02", ["(d/dx(sinx)·x - sinx·d/dx(x))/x²"], "quotient rule setup")
I("deriv-power-01", ["d/dx(x^5) - 3d/dx(x²) + 4d/dx(x)"], "term by term setup")
I("deriv-trig-01", ["f'(x) = sec²(4x)·d/dx(4x)"], "prefix and unevaluated derivative")
I("alg-factor-03", ["x² + 3x + 4x + 12", "x(x+3) + 4(x+3)"], "grouping done, not factored")
I("alg-expand-01", ["3(x²+x−2)"], "partially expanded, unicode minus")
I("eq-quad-04", ["x = (4 ± √20)/2"], "formula applied, not simplified")
I("eq-linear-02", ["2x−6 = x+4", "x−6 = 4"], "unicode minus, x not isolated")
I("alg-simplify-02", ["5x − x + 4"], "like terms not all combined")
I("int-power-01", ["6x³/3 − 4x²/2 + 5x + C"], "coefficients not simplified (debatable: some teachers accept this)")


# ================================================================== own reader
_FUNCS = {
    "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan, "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh, "log10": lambda a: sp.log(a, 10),
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "sec": sp.sec, "csc": sp.csc, "cot": sp.cot,
    "ln": sp.log, "log": sp.log, "sqrt": sp.sqrt, "exp": sp.exp, "abs": sp.Abs,
}
_FNAMES = sorted(_FUNCS, key=len, reverse=True)
_UNI = {"−": "-", "×": "*", "·": "*", "⋅": "*", "÷": "/", "π": "pi", "√": "sqrt", "²": "^2", "³": "^3"}


def _tokens(s: str):
    s = s.replace("d/dx", "DDX")
    toks, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch.isspace():
            i += 1
        elif ch.isdigit() or (ch == "." and i + 1 < len(s) and s[i + 1].isdigit()):
            j = i
            while j < len(s) and (s[j].isdigit() or s[j] == "."):
                j += 1
            toks.append(("NUM", s[i:j]))
            i = j
        elif ch.isalpha():
            if s.startswith("DDX", i):
                toks.append(("DDX", "DDX"))
                i += 3
                continue
            for f in _FNAMES:
                if s.startswith(f, i):
                    toks.append(("FUNC", f))
                    i += len(f)
                    break
            else:
                if s.startswith("pi", i):
                    toks.append(("VAR", "pi"))
                    i += 2
                else:
                    toks.append(("VAR", ch))
                    i += 1
        elif ch in "+-/^(),":
            toks.append((ch, ch))
            i += 1
        elif ch == "*":
            if s.startswith("**", i):
                toks.append(("^", "^"))
                i += 2
            else:
                toks.append(("*", "*"))
                i += 1
        else:
            raise ValueError(f"unexpected character {ch!r}")
    return toks


def _to_python(toks):
    out, i, n = [], 0, len(toks)

    def operand_end(k):
        return k in ("NUM", "VAR", ")")

    def operand_start(k):
        return k in ("NUM", "VAR", "FUNC", "DDX", "(")

    def emit(kind, val):
        prev = out[-1][0] if out else None
        if prev and operand_end(prev) and operand_start(kind):
            out.append(("*", "*"))
        out.append((kind, val))

    while i < n:
        kind, val = toks[i]
        if kind == "NUM":
            emit("NUM", f"R('{val}')")
        elif kind == "VAR":
            emit("VAR", {"e": "E", "pi": "pi"}.get(val, f"S('{val}')") if val != "x" else "x")
        elif kind == "DDX":
            emit("DDX", "D")
        elif kind == "FUNC":
            # sin^2(x) style power
            if i + 3 < n and toks[i + 1][0] == "^" and toks[i + 2][0] == "NUM" and toks[i + 3][0] == "(":
                emit("(", "(")
                out.append(("FUNC", f"F['{val}']"))
                j = i + 3
                depth, k = 0, j
                while True:
                    if toks[k][0] == "(":
                        depth += 1
                    elif toks[k][0] == ")":
                        depth -= 1
                        if depth == 0:
                            break
                    k += 1
                out.extend(_to_python(toks[j:k + 1]))
                out.append((")", ")"))
                out.append(("^", "**"))
                out.append(("NUM", f"R('{toks[i + 2][1]}')"))
                i = k + 1
                continue
            if i + 1 < n and toks[i + 1][0] == "(":
                emit("FUNC", f"F['{val}']")
            elif i + 2 < n and toks[i + 1][0] == "FUNC" and toks[i + 2][0] == "(":
                depth, k = 0, i + 2
                while True:
                    depth += (toks[k][0] == "(") - (toks[k][0] == ")")
                    if depth == 0:
                        break
                    k += 1
                emit("FUNC", f"F['{val}']")
                out.append(("(", "("))
                out.extend(_to_python(toks[i + 1:k + 1]))
                out.append((")", ")"))
                i = k + 1
                continue
            else:  # bare argument: a run of numbers and variables, e.g. "sin x", "cos 2x", "sqrt 5"
                j = i + 1
                run = []
                while j < n and toks[j][0] in ("NUM", "VAR"):
                    run.append(toks[j])
                    j += 1
                if not run:
                    raise ValueError(f"function {val} without argument")
                emit("FUNC", f"F['{val}']")
                out.append(("(", "("))
                out.extend(_to_python(run))
                out.append((")", ")"))
                i = j
                continue
        elif kind == "^":
            out.append(("^", "**"))
        elif kind == "(":
            emit("(", "(")
        else:
            out.append((kind, val))
        i += 1
    return out


def read(text: str, evaluate: bool = True):
    s = text
    for k, v in _UNI.items():
        s = s.replace(k, v)
    s = s.replace("[", "(").replace("]", ")")
    s = re.sub(r"\|([^|]*)\|", r"abs(\1)", s)
    code = "".join(v for _, v in _to_python(_tokens(s)))
    ns = {"R": sp.Rational, "S": sp.Symbol, "x": X, "E": sp.E, "pi": sp.pi, "F": _FUNCS,
          "D": lambda inner: sp.Derivative(inner, X), "__builtins__": {}}
    ns["S"] = lambda n: CC if n == "C" else sp.Symbol(n)
    if evaluate:
        return eval(code, ns)
    with sp.evaluate(False):
        return eval(code, ns)


PREFIX = re.compile(r"^\s*(f'\s*\(\s*x\s*\)|y'|dy/dx)\s*=\s*")


def strip_prefix(text: str):
    m = PREFIX.match(text)
    return (text[m.end():], True) if m else (text, False)


# ============================================================== math checks
POINTS = [-3.7, -2.3, -1.1, -0.45, 0.35, 0.8, 1.6, 2.9, 3.4, 5.3]


def _vals(e):
    e = e.subs({s: 0 for s in e.free_symbols if s != X})
    if e.has(sp.sec, sp.csc, sp.cot):
        e = e.rewrite(sp.cos)
    f = sp.lambdify(X, e, "numpy")
    out = []
    for p in POINTS:
        try:
            with np.errstate(all="ignore"):
                v = complex(f(p))
        except Exception:
            v = complex("nan")
        out.append(v)
    return out


def equiv(a, b) -> bool:
    try:
        va, vb = _vals(a), _vals(b)
        n = 0
        for u, v in zip(va, vb):
            if not (np.isfinite(u) and np.isfinite(v)) or abs(u.imag) > 1e-9 or abs(v.imag) > 1e-9:
                continue
            n += 1
            if abs(u - v) > 1e-7 * (1 + abs(u) + abs(v)):
                return False
        if n >= 3:
            return True
    except Exception:
        pass
    return sp.simplify(a - b) == 0


def split_top(s: str):
    parts, depth, cur, i = [], 0, "", 0
    while i < len(s):
        ch = s[i]
        depth += (ch == "(") - (ch == ")")
        if depth == 0 and ch == ",":
            parts.append(cur)
            cur = ""
        elif depth == 0 and s[i:i + 4] == " or ":
            parts.append(cur)
            cur = ""
            i += 3
        else:
            cur += ch
        i += 1
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def pieces(text: str):
    t = text.replace("+-", "±").replace("+/-", "±")
    res = []
    for part in split_top(t):
        alts = [part]
        while any("±" in a for a in alts):
            alts = [b for a in alts for b in ((a.replace("±", "+", 1), a.replace("±", "-", 1)) if "±" in a else (a,))]
        for a in alts:
            res.append(a if "=" in a else f"x = {a}")
    return res


def sides(piece: str):
    lhs, rhs = piece.split("=")
    return lhs, rhs


def solution_set(text: str):
    sols = set()
    for p in pieces(text):
        l, r = sides(p)
        s = sp.solveset(sp.Eq(read(l), read(r)), X, domain=sp.S.Reals)
        if not isinstance(s, sp.FiniteSet):
            raise ValueError(f"non-finite solution set for {p}: {s}")
        sols |= set(s)
    return sols


def same_set(a, b):
    fa, fb = sorted(float(sp.N(v)) for v in a), sorted(float(sp.N(v)) for v in b)
    return len(fa) == len(fb) and all(abs(u - v) < 1e-9 for u, v in zip(fa, fb))


def subset(a, b):
    fb = [float(sp.N(v)) for v in b]
    return all(any(abs(float(sp.N(u)) - v) < 1e-9 for v in fb) for u in a)


def body(problem, text):
    """Reader result for non-equation problems (prefix stripped)."""
    return read(strip_prefix(text)[0])


def target(problem):
    t = problem["type"]
    if t == "derivative":
        return sp.diff(read(problem["expr"]), X)
    if t == "solve":
        return solution_set(problem["equation"])
    return read(problem["expr"])


def valid(problem, text, tgt, i, n, kind):
    t = problem["type"]
    if t == "solve":
        s = solution_set(text)
        if same_set(s, tgt):
            return True
        # squaring step of the radical problem: superset allowed on lines that are not the final line
        return problem["id"] == "eq-radical-01" and (i < n - 1 or kind == "incomplete") and subset(tgt, s)
    e = body(problem, text)
    if t == "derivative":
        return equiv(e.doit(), tgt)
    if t == "integral":
        xr = sp.Symbol("xr", real=True)
        d = sp.diff(e.subs(X, xr), xr).subs(xr, X)
        return equiv(d, read(problem["expr"]))
    return equiv(e, tgt)


def flat(node, cls):
    """Flatten nested unevaluated Add/Mul."""
    if isinstance(node, cls):
        out = []
        for a in node.args:
            out.extend(flat(a, cls))
        return out
    return [node]


def _terms_clean(term):
    facs = flat(term, sp.Mul)
    bases = []
    for f in facs:
        if f.is_Number:
            continue
        b, _ = f.as_base_exp()
        if b.is_Add:
            return False
        bases.append(b)
    nums = [f for f in facs if f.is_Number]
    return len(bases) == len(set(bases)) and len(nums) <= 1


def numeric_arith(u) -> bool:
    """True if the unevaluated tree still contains arithmetic on plain numbers (5*2, 6x/3, 2+3, 3^2) or a reducible fraction."""
    if u.is_Atom:
        return False
    nodes = [u] + list(sp.preorder_traversal(u))
    for nd in nodes:
        if isinstance(nd, sp.Add):
            if sum(1 for a in flat(nd, sp.Add) if a.is_Rational) >= 2:
                return True
        if isinstance(nd, sp.Mul):
            nums = [a for a in flat(nd, sp.Mul) if a.is_number and a != -1]
            if len(nums) >= 2:
                num, den = 1, 1
                plain = 0
                for a in nums:
                    if a.is_Pow and a.exp == -1 and a.base.is_Integer:
                        den *= int(a.base)
                    elif a.is_Integer:
                        num *= abs(int(a))
                        plain += 1
                    else:
                        return False if a.is_Rational else False
                if plain >= 2 or sp.igcd(num, den) > 1:
                    return True
        if isinstance(nd, sp.Pow) and nd.base.is_Number and nd.exp.is_Number and nd.exp != -1 and not nd.exp.is_Rational is False:
            if nd.exp.is_Integer and nd.exp > 0:
                return True
    return False


def finished(problem, text):
    t = problem["type"]
    if t == "solve":
        for p in pieces(text):
            l, r = sides(p)
            if l.strip() != "x" or read(r).has(X):
                return False
            if numeric_arith(read(r, evaluate=False)) or sp.count_ops(read(r, evaluate=False)) > sp.count_ops(read(r)):
                return False
        return True
    u = read(strip_prefix(text)[0], evaluate=False)
    e = read(strip_prefix(text)[0])
    if t == "expand":
        terms = flat(u, sp.Add)
        return all(_terms_clean(tm) for tm in terms) and len(terms) == len(sp.Add.make_args(sp.expand(e)))
    if t == "factor":
        if u.is_Add:
            return False
        for f in flat(u, sp.Mul):
            b, _ = f.as_base_exp()
            if b.is_Number:
                continue
            fl = sp.factor_list(b)[1]
            if len(fl) > 1 or (fl and fl[0][1] > 1):
                return False
        return True
    if t == "simplify":
        best = min(sp.count_ops(c) for c in (e, sp.simplify(e), sp.cancel(e), sp.factor(e), sp.together(e)))
        return sp.count_ops(u) <= best
    if u.has(sp.Derivative):
        return False
    return not numeric_arith(u)


# ======================================================== parser second opinion
def parser_notes(problem, steps):
    notes = []
    for i, line in enumerate(steps):
        stripped, had_prefix = strip_prefix(line)
        try:
            if problem["type"] == "solve":
                targets = []
                for p in pieces(line):
                    targets.extend(sides(p))
                for s in targets:
                    mine, theirs = read(s), _engine_parse(s, "x")
                    if not equiv(mine, theirs):
                        raise ValueError(f"side {s!r} read as {theirs}")
            else:
                mine = read(stripped)
                if had_prefix:
                    try:
                        _engine_parse(line, "x")
                    except Exception as exc:
                        notes.append(f"line {i}: prefix not accepted by parse_math ({type(exc).__name__}); engine layer may or may not strip it")
                theirs = _engine_parse(stripped, "x")
                if not equiv(mine.doit() if mine.has(sp.Derivative) else mine, theirs.doit() if theirs.has(sp.Derivative) else theirs):
                    raise ValueError(f"read as {theirs}")
        except Exception as exc:
            notes.append(f"parser may misread line {i} {line!r}: {type(exc).__name__}: {exc}")
    return notes


# ================================================================= verification
def verify(case, problem, tgt):
    steps, kind = case["steps"], case["kind"]
    n = len(steps)
    bad = []

    def v(i):
        return valid(problem, steps[i], tgt, i, n, kind)

    if kind == "error":
        idx = case["idx"]
        for i in range(idx):
            if not v(i):
                bad.append(f"line {i} should be valid: {steps[i]}")
        if case["type"] == "extraneous_solution":
            s = solution_set(steps[idx])
            if idx != n - 1 or not (subset(tgt, s) and not same_set(s, tgt)):
                bad.append("extraneous line must be last and a strict superset")
        elif v(idx):
            bad.append(f"line {idx} should be wrong but is valid: {steps[idx]}")
        for i in range(idx + 1, n):
            try:
                body(problem, steps[i]) if problem["type"] != "solve" else pieces(steps[i])
            except Exception as exc:
                bad.append(f"later line {i} unreadable: {exc}")
    else:
        for i in range(n):
            if not v(i):
                bad.append(f"line {i} should be valid: {steps[i]}")
        fin = finished(problem, steps[-1])
        if kind == "correct" and not fin:
            bad.append("last line not finished")
        if kind == "incomplete" and fin:
            bad.append("last line is finished")
    return bad


def build(problems: dict):
    """Return (records, failures) for the notation extension."""
    records, failures = [], []
    for n, c in enumerate(CASES, 1):
        cid = f"rn-{n:03d}"
        pr = problems.get(c["problem_id"])
        if pr is None:
            failures.append((cid, "unknown problem"))
            continue
        try:
            msgs = verify(c, pr, target(pr))
            notes = parser_notes(pr, c["steps"])
        except Exception as exc:
            msgs, notes = [f"exception {type(exc).__name__}: {exc}"], []
        if msgs:
            failures.append((cid, f"{c['problem_id']} {c['steps']} :: " + "; ".join(msgs)))
            continue
        rec = {
            "id": cid,
            "problem_id": c["problem_id"],
            "kind": c["kind"],
            "steps": c["steps"],
            "expected_first_error_index": c["idx"],
            "expected_type": c["type"],
            "expected_final_status": {"error": "incorrect", "correct": "correct", "incomplete": "incomplete"}[c["kind"]],
            "operator": None,
            "style": "hand-written",
            "note": c["note"],
            "set": "notation",
        }
        if c["alt"]:
            rec["alt_types"] = c["alt"]
        if notes:
            rec["parser_notes"] = notes
        records.append(rec)
    return records, failures


if __name__ == "__main__":
    import json
    probs = {p["id"]: p for p in json.loads((HERE.parent / "data" / "problems.json").read_text())}
    recs, fails = build(probs)
    print(len(recs), "ok,", len(fails), "failed")
    for cid, m in fails:
        print(" ", cid, m)
    print(sum(1 for r in recs if r.get("parser_notes")), "with parser notes")
