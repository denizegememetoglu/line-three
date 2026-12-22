"""Shared math helpers for the data validators and the benchmark.

Everything here is independent of the engine's checking logic: it only uses
the canonical parser (line_three_engine.parse) and SymPy. It answers questions
such as "is this line equivalent to the target", "what is the real solution
set of this equation line" and "is the line in the asked final form".
"""
from __future__ import annotations

import re
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))

import numpy as np  # noqa: E402
import sympy as sp  # noqa: E402
from sympy.printing.str import StrPrinter  # noqa: E402

from line_three_engine.parse import ParseError, normalize, parse_math  # noqa: E402,F401

warnings.filterwarnings("ignore")
X = sp.Symbol("x")
C = sp.Symbol("C")
POINTS = [-3.7, -2.3, -1.1, -0.45, 0.35, 0.8, 1.6, 2.9, 3.4, 5.3]


# ----------------------------------------------------------------- parsing
def pm(text: str, evaluate: bool = True) -> sp.Expr:
    return parse_math(text, "x", evaluate=evaluate)


def split_top(s: str, seps=(",",)) -> list[str]:
    """Split on commas and the word ' or ' outside parentheses."""
    parts, depth, cur = [], 0, ""
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if depth == 0 and ch == ",":
            parts.append(cur)
            cur = ""
            i += 1
            continue
        if depth == 0 and s[i:i + 4] == " or ":
            parts.append(cur)
            cur = ""
            i += 4
            continue
        cur += ch
        i += 1
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def expand_pm(piece: str) -> list[str]:
    """Expand +- / ± into the alternatives."""
    piece = piece.replace("+-", "±").replace("+/-", "±")
    if "±" not in piece:
        return [piece]
    out = [piece]
    while any("±" in p for p in out):
        nxt = []
        for p in out:
            if "±" in p:
                nxt.append(p.replace("±", "+", 1))
                nxt.append(p.replace("±", "-", 1))
            else:
                nxt.append(p)
        out = nxt
    return out


def line_pieces(text: str) -> list[str]:
    """'x = 2 or x = -3' / 'x = ±3' / 'x = 2, -3' -> list of 'lhs = rhs' strings."""
    pieces: list[str] = []
    for part in split_top(normalize(text).replace("±", "±")):
        for alt in expand_pm(part):
            if "=" not in alt:
                alt = f"x = {alt}"
            pieces.append(alt)
    return pieces


def piece_eq(piece: str, evaluate: bool = True) -> tuple[sp.Expr, sp.Expr]:
    lhs, rhs = piece.split("=")
    return pm(lhs, evaluate), pm(rhs, evaluate)


def is_equation(text: str) -> bool:
    return "=" in text


# ------------------------------------------------------------ equivalence
def _vals(e: sp.Expr):
    e = e.subs(C, 0)
    if e.has(sp.sec, sp.csc, sp.cot):
        e = e.rewrite(sp.cos)
    f = sp.lambdify(X, e, "numpy")
    out = []
    for p in POINTS:
        try:
            with np.errstate(all="ignore"):
                v = complex(f(complex(p)))
        except Exception:
            v = complex("nan")
        out.append(v)
    return out


def equiv(a: sp.Expr, b: sp.Expr) -> bool:
    """Numeric equivalence at sample points; symbolic fallback."""
    try:
        va, vb = _vals(a), _vals(b)
    except Exception:
        va = vb = []
    n = 0
    for u, v in zip(va, vb):
        if not (np.isfinite(u) and np.isfinite(v)):
            continue
        if abs(u.imag) > 1e-9 or abs(v.imag) > 1e-9:
            continue
        n += 1
        if abs(u - v) > 1e-7 * (1 + abs(u) + abs(v)):
            return False
    if n >= 3:
        return True
    try:
        return sp.simplify(a - b) == 0
    except Exception:
        return False


def solution_set(text: str):
    """Real solution set of a line (equation, alternatives, +-)."""
    sols = set()
    for p in line_pieces(text):
        lhs, rhs = piece_eq(p)
        s = sp.solveset(sp.Eq(lhs, rhs), X, domain=sp.S.Reals)
        if not isinstance(s, sp.FiniteSet):
            raise ValueError(f"non-finite solution set for '{p}': {s}")
        sols |= set(s)
    return sp.FiniteSet(*sols)


def sets_equal(a, b) -> bool:
    fa = sorted(float(sp.N(v)) for v in a)
    fb = sorted(float(sp.N(v)) for v in b)
    return len(fa) == len(fb) and all(abs(u - v) < 1e-9 for u, v in zip(fa, fb))


def sets_subset(a, b) -> bool:
    fb = [float(sp.N(v)) for v in b]
    return all(any(abs(float(sp.N(u)) - v) < 1e-9 for v in fb) for u in a)


def target_of(problem: dict):
    """Canonical target object of a problem."""
    t = problem["type"]
    if t == "derivative":
        return sp.diff(pm(problem["expr"]), X)
    if t == "solve":
        return solution_set(problem["equation"])
    return pm(problem["expr"])


def line_matches(problem: dict, text: str, target=None, allow_superset: bool = False) -> bool:
    """Is this line a correct (equivalent) line for the problem?"""
    t = problem["type"]
    target = target_of(problem) if target is None else target
    if t == "solve":
        s = solution_set(text)
        if allow_superset:
            return sets_subset(target, s)
        return sets_equal(s, target)
    e = pm(text)
    if t == "derivative":
        return equiv(e.doit(), target)
    if t == "integral":
        return equiv(sp.diff(e.subs(C, 0), X), pm(problem["expr"]))
    return equiv(e, target)


def lines_equivalent(problem: dict, a: str, b: str) -> bool:
    """Do two lines mean the same thing (used to compare a wrong line with the reference line)."""
    t = problem["type"]
    if t == "solve":
        return sets_equal(solution_set(a), solution_set(b))
    ea, eb = pm(a), pm(b)
    if t == "derivative":
        return equiv(ea.doit(), eb.doit())
    if t == "integral":
        return equiv(sp.diff(ea.subs(C, 0), X), sp.diff(eb.subs(C, 0), X))
    return equiv(ea, eb)


# ---------------------------------------------------------- final forms
def is_expanded(e: sp.Expr) -> bool:
    return sp.expand(e) == e


def is_factored(e: sp.Expr) -> bool:
    f = sp.factor(e)
    return f == e or (sp.expand(f - e) == 0 and sp.count_ops(f) == sp.count_ops(e) and f.func == e.func)


def is_simplified(e: sp.Expr) -> bool:
    return sp.count_ops(sp.simplify(e)) >= sp.count_ops(e)


def is_isolated(text: str) -> bool:
    for p in line_pieces(text):
        lhs, rhs = piece_eq(p)
        if lhs != X or rhs.has(X):
            return False
    return True


def is_finished(problem: dict, text: str) -> bool:
    """Is this (valid) line a finished answer in the asked form?"""
    t = problem["type"]
    if t == "solve":
        return is_isolated(text)
    e = pm(text)
    if t == "derivative":
        return not e.has(sp.Derivative)
    if t == "expand":
        return is_expanded(e)
    if t == "factor":
        return is_factored(e)
    if t == "integral":
        return not e.has(sp.Integral)
    return is_simplified(e)


# -------------------------------------------------------------- printing
class StudentPrinter(StrPrinter):
    def _print_Derivative(self, expr):
        return "d/dx(%s)" % self._print(expr.args[0])


def to_student(e, order=None) -> str:
    s = StudentPrinter({"order": order} if order else {}).doprint(e)
    s = s.replace("**", "^")
    s = re.sub(r"(?<![\w.^])(\d+)\*([A-Za-z(])", r"\1\2", s)
    s = s.replace("E^", "e^")
    s = re.sub(r"\bE\b", "e", s)
    return s


def eq_to_student(lhs, rhs) -> str:
    return f"{to_student(lhs)} = {to_student(rhs)}"


# ------------------------------------------------- unevaluated-tree helpers
def rebuild(e, args):
    try:
        if isinstance(e, sp.Derivative):
            return sp.Derivative(*args, evaluate=False)
        return e.func(*args, evaluate=False)
    except TypeError:
        return e.func(*args)


def tidy(e):
    """Flatten nested Mul/Add and fold numeric factors, keeping the written order."""
    if not e.args or e.is_Atom:
        return e
    args = [tidy(a) for a in e.args]
    if isinstance(e, sp.Mul):
        flat = []
        for a in args:
            flat.extend(a.args if isinstance(a, sp.Mul) else [a])
        coef = sp.Integer(1)
        rest = []
        for a in flat:
            if a.is_Number:
                coef = coef * a
            else:
                rest.append(a)
        if not rest:
            return coef
        parts = ([] if coef == 1 else [coef]) + rest
        return parts[0] if len(parts) == 1 else sp.Mul(*parts, evaluate=False)
    if isinstance(e, sp.Add):
        flat = []
        for a in args:
            flat.extend(a.args if isinstance(a, sp.Add) else [a])
        return flat[0] if len(flat) == 1 else sp.Add(*flat, evaluate=False)
    return rebuild(e, args)
