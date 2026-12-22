"""Problem loading and the 'is the final line a finished answer' check."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import sympy as sp

from . import numeric as nm
from .equations import SolSet, solve_real
from .forms import (first_unexpanded, first_unfactored, is_expanded, is_factored, is_simplified)
from .parse import ParseError, parse_equation, parse_math
from .printer import fmt

TYPES = ("simplify", "expand", "factor", "solve", "derivative", "integral")


@dataclass
class Prob:
    type: str
    var: str
    x: sp.Symbol
    expr_raw: Optional[sp.Basic] = None
    expr_ev: Optional[sp.Basic] = None
    eq_ev: Optional[sp.Eq] = None
    eq_raw: Optional[sp.Eq] = None
    target: Optional[sp.Basic] = None
    source: str = ""          # the expression or equation as the problem writes it
    _solset: Optional[SolSet] = None

    def solset(self) -> SolSet:
        if self._solset is None:
            self._solset = solve_real(self.eq_ev.lhs - self.eq_ev.rhs, self.x)
        return self._solset


def load_problem(p: dict) -> Prob:
    """Parse a problem dict; raises ParseError with a readable message."""
    t = (p.get("type") or "").strip().lower()
    if t not in TYPES:
        raise ParseError(f"I don't know the problem type '{t}'. Use simplify, expand, factor, solve, derivative or integral.")
    var = (p.get("var") or "x")
    x = sp.Symbol(var)
    pr = Prob(t, var, x)
    if t == "solve":
        text = p.get("equation") or ""
        pr.source = text
        pr.eq_ev = parse_equation(text, var)
        try:
            pr.eq_raw = parse_equation(text, var, evaluate=False)
        except Exception:
            pr.eq_raw = pr.eq_ev
        return pr
    text = p.get("expr") or ""
    pr.source = text
    pr.expr_ev = parse_math(text, var)
    try:
        pr.expr_raw = parse_math(text, var, evaluate=False)
    except Exception:
        pr.expr_raw = pr.expr_ev
    if t == "derivative":
        pr.target = nm.safe_diff(pr.expr_ev, x)
    return pr


def is_finished(pr: Prob, raw: sp.Basic, ev: sp.Basic) -> Tuple[bool, str, str]:
    """(finished, reason, focus) for the last line of an otherwise valid solution."""
    t = pr.type
    if t == "expand":
        if is_expanded(raw, ev):
            return True, "", ""
        node = first_unexpanded(raw)
        return False, "not_expanded", fmt(node if node is not None else raw)
    if t == "factor":
        if is_factored(raw, pr.expr_ev):
            return True, "", ""
        node = first_unfactored(raw)
        return False, "not_factored", fmt(node if node is not None else raw)
    if t == "simplify":
        if is_simplified(raw, ev, pr.expr_ev, pr.expr_raw):
            return True, "", ""
        return False, "not_simplified", fmt(raw)
    if t == "derivative":
        if ev.has(sp.Derivative):
            # the first one in reading order (a set of atoms would pick a different one on each run)
            written = [n for n in sp.preorder_traversal(raw) if isinstance(n, sp.Derivative)]
            d = written[0] if written else min(ev.atoms(sp.Derivative), key=sp.default_sort_key)
            return False, "unevaluated", fmt(d)
        return True, "", ""
    return True, "", ""
