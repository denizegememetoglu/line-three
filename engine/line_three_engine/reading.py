"""Read a line the way the student wrote it, so feedback can quote their own pieces.

SymPy reorders and combines terms, so quoting a printed expression would show the
student something they never typed. These helpers cut the written string into its
top-level terms, brackets and sides, and only then ask SymPy what a piece is worth.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

import sympy as sp

from .parse import ParseError, parse_math

_FUNC_END = re.compile(r"(?:sin|cos|tan|sec|csc|cot|sinh|cosh|tanh|ln|log|log10|exp|sqrt|abs|asin|acos|atan|"
                       r"arcsin|arccos|arctan|d/d[a-z])(?:\^\(?-?\d+\)?)?\s*$")


def value(s: str, var: str = "x", evaluate: bool = True) -> Optional[sp.Basic]:
    try:
        return parse_math(s, var, evaluate=evaluate)
    except (ParseError, Exception):
        return None


def terms(s: str) -> List[str]:
    """Top-level terms as written, each keeping its own minus sign: ``3x + 6 - 2(x - 1)`` -> 3x, 6, -2(x - 1)."""
    out: List[str] = []
    depth, start, sign = 0, 0, ""

    def push(end):
        body = s[start:end].strip()
        if body:
            out.append(sign + body)

    for i, ch in enumerate(s):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch in "+-" and depth == 0:
            before = s[:i].rstrip()
            if before and before[-1] not in "^*/=+-":
                push(i)
                start, sign = i + 1, "-" if ch == "-" else ""
            elif not before or before[-1] in "=+-":
                start, sign = i + 1, ("-" if (ch == "-") != (sign == "-") else "")
    push(len(s))
    return out


def sides(s: str) -> List[str]:
    return [p.strip() for p in s.split("=")] if s.count("=") == 1 else [s.strip()]


@dataclass
class Bracket:
    term: str          # the whole term as written, e.g. -2(x - 1)
    outer: str         # what stands in front: -2, -, 3x or ""
    text: str          # the bracket with its parentheses, e.g. (x - 1)
    inner: List[str]   # its terms: x, -1
    after: str         # what follows: ^2, /2, (x + 3) or ""


def brackets(term: str) -> List[Bracket]:
    """Bracketed sums inside one term (function arguments are not brackets)."""
    out: List[Bracket] = []
    depth, start = 0, -1
    for i, ch in enumerate(term):
        if ch == "(":
            if depth == 0:
                start = i
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and start >= 0:
                inner = terms(term[start + 1:i])
                front = term[:start]
                if len(inner) >= 2 and not _FUNC_END.search(front):
                    outer = front.strip().rstrip("*").strip()
                    out.append(Bracket(term, outer, term[start:i + 1], inner, term[i + 1:].strip()))
    return out


def all_brackets(line: str) -> List[Bracket]:
    return [b for side in sides(line) for t in terms(side) for b in brackets(t)]


def parts(expr: Optional[sp.Basic]) -> dict:
    """{monomial: coefficient} of an expression multiplied out."""
    if expr is None:
        return {}
    try:
        e = sp.expand(expr)
        out: dict = {}
        for t in sp.Add.make_args(e):
            c, m = t.as_coeff_Mul()
            out[m] = out.get(m, 0) + c
        return {m: c for m, c in out.items() if c != 0}
    except Exception:
        return {}


def side_value(s: str, var: str) -> Optional[sp.Basic]:
    """An expression, or left side minus right side of an equation."""
    p = sides(s)
    if len(p) == 1:
        return value(p[0], var)
    a, b = value(p[0], var), value(p[1], var)
    return None if a is None or b is None else a - b


def numbers(*texts: str) -> set:
    return {n for t in texts for n in re.findall(r"\d+", t or "")}


def strip_marks(s: str) -> str:
    return s.replace("`", "")
