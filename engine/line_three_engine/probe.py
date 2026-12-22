"""Plug a number in: a concrete check of one line against the line above it.

Separate from the verdict: the status of the line still comes from ``check_solution``; this only finds a
number that shows it. Safety by construction, because the spoiler guard does not judge bare numbers:

* simplify/expand/factor: values of the problem and the student's own lines. Nothing is shown when the
  expression is constant, since its value would be the answer.
* integral: derivatives of the student's lines against the integrand, which the problem already gives.
* derivative: only for a line that is right, at one non-integer point with two significant digits. For a
  wrong line the ratio of the two numbers can give away the missing factor, so nothing is shown.
* solve: a right line gets a statement without numbers. A wrong line gets one value that satisfies it but
  not the line above. A value that solves the problem is never shown.
"""
from __future__ import annotations

import sympy as sp

from . import numeric as nm
from .check import check_solution, parse_line
from .equations import line_eq, parse_solve_line, set_notation, solve_real
from .parse import clean_line, normalize
from .problem import load_problem

_NOTHING = {"ok": False}
_POINTS = (sp.Integer(2), sp.Integer(3), sp.Integer(-1), sp.Integer(4), sp.Rational(1, 2), sp.Integer(5))
_DERIVATIVE_POINT = sp.Rational(13, 10)
_MAX_SHOWN = 1000


def probe(problem: dict, steps: list, index: int) -> dict:
    try:
        return _probe(problem, steps, int(index))
    except Exception:
        return dict(_NOTHING)


def _probe(problem: dict, steps: list, index: int) -> dict:
    result = check_solution(problem, steps, 1)
    status = result["steps"][index]["status"] if 0 <= index < len(steps) else None
    pr = load_problem(problem)
    if status == "valid" or (status == "restatement" and pr.type == "solve"):
        kind = "same"
    elif status == "invalid":
        kind = "differ"
    else:
        return dict(_NOTHING)
    accepted = ("valid", "restatement") if pr.type == "solve" else ("valid",)
    above = next((i for i in range(index - 1, -1, -1) if result["steps"][i]["status"] in accepted), None)
    out = {"ok": True, "kind": kind, "above_index": above}
    if pr.type == "solve":
        return _solve(pr, steps, index, above, out)
    return _values(pr, steps, index, above, out)


def _solve(pr, steps, index, above, out):
    if out["kind"] == "same":
        return {**out, "type": "solutions"}
    line = _solutions(pr, steps[index])
    before = pr.solset() if above is None else _solutions(pr, steps[above])
    truth = pr.solset()
    if line is None or before is None or before.kind != "finite" or truth.kind != "finite":
        return dict(_NOTHING)
    if line.kind != "finite":
        return dict(_NOTHING)
    for v in line.values:
        if not (v.is_Rational and abs(v) <= _MAX_SHOWN and v.q <= 100):
            continue
        if any(nm.equal(v, u, pr.var) is not False for u in list(before.values) + list(truth.values)):
            continue
        return {**out, "type": "root", "x": str(v)}
    return dict(_NOTHING)


def _solutions(pr, text):
    line = parse_solve_line(set_notation(normalize(clean_line(text)), pr.var), pr.var)
    if line.kind in ("list", "union"):
        return _Set("finite", line.values)
    ev, _ = line_eq(line, pr.x)
    return None if ev is None else solve_real(ev.lhs - ev.rhs, pr.x)


class _Set:
    def __init__(self, kind, values):
        self.kind, self.values = kind, values


def _values(pr, steps, index, above, out):
    if pr.type == "derivative" and out["kind"] == "differ":
        return dict(_NOTHING)

    def expr(i):
        e = nm.safe_doit(parse_line(steps[i], pr).ev)
        return nm.safe_diff(e, pr.x) if pr.type == "integral" else e

    if pr.type == "integral":
        before = pr.expr_ev
    elif above is not None:
        before = expr(above)
    else:
        before = pr.target if pr.type == "derivative" else pr.expr_ev
    line = expr(index)
    if (before.free_symbols | line.free_symbols) - {pr.x} or _constant(before, pr.x):
        return dict(_NOTHING)
    points = (_DERIVATIVE_POINT,) if pr.type == "derivative" else _POINTS
    for x in points:
        a, b = _at(before, pr.x, x), _at(line, pr.x, x)
        if a is None or b is None:
            continue
        same = abs(a - b) <= 1e-9 * (1 + abs(a))
        if same != (out["kind"] == "same"):
            continue
        digits = 2 if pr.type == "derivative" else 4
        shown_a, shown_b = _show(a, digits), _show(b, digits)
        if (shown_a == shown_b) != same:
            continue
        kind = "slope" if pr.type == "integral" else "value"
        return {**out, "type": kind, "x": _show(sp.N(x), 4), "above": shown_a, "line": shown_b}
    return dict(_NOTHING)


def _constant(e, x):
    """(2x + 2)/(x + 1) contains x but is just 2: its value would be the answer."""
    seen = [v for v in (_at(e, x, p) for p in _POINTS) if v is not None]
    return len(seen) < 2 or all(abs(v - seen[0]) <= 1e-9 for v in seen)


def _at(e, x, value):
    v = sp.N(e.subs(x, value), 20)
    if not v.is_number or v.is_real is not True or v.has(sp.zoo, sp.nan) or abs(v) > _MAX_SHOWN:
        return None
    return v


def _show(v, digits):
    f = float(v)
    if abs(f - round(f)) < 1e-9:
        return str(int(round(f)))
    return f"{f:.{digits}g}"


# ---------------------------------------------------------------------------
# A table of numbers: every line at the same x
# ---------------------------------------------------------------------------

_TABLE_TYPES = ("simplify", "expand", "factor")
_TABLE_XS = range(-5, 9)


def table(problem: dict, steps: list) -> dict:
    """The value of the problem and of every line at a few x.

    Only for simplify/expand/factor, where every line must equal the problem's expression, so the numbers are
    all computable from what the student already sees. A value of x is offered only when every line is defined
    there and a line matches the problem exactly when it is equivalent to it (no accidental agreement).
    """
    try:
        return _table(problem, steps)
    except Exception:
        return dict(_NOTHING)


def _table(problem, steps):
    pr = load_problem(problem)
    if pr.type not in _TABLE_TYPES or not steps:
        return dict(_NOTHING)
    exprs = [nm.safe_doit(parse_line(s, pr).ev) for s in steps]
    everything = [pr.expr_ev, *exprs]
    if any(e.free_symbols - {pr.x} for e in everything) or _constant(pr.expr_ev, pr.x):
        return dict(_NOTHING)
    same = [nm.equal(e, pr.expr_ev, pr.var) for e in exprs]
    if any(s is None for s in same):
        return dict(_NOTHING)
    xs, truth, lines = [], [], [[] for _ in exprs]
    for x in _TABLE_XS:
        values = [_at(e, pr.x, sp.Integer(x)) for e in everything]
        if any(v is None for v in values):
            continue
        a, rest = values[0], values[1:]
        if any((abs(v - a) <= 1e-9 * (1 + abs(a))) != s for v, s in zip(rest, same)):
            continue
        shown = [_show(v, 3) for v in values]
        if any((t == shown[0]) != s for t, s in zip(shown[1:], same)):
            continue
        xs.append(x)
        truth.append(shown[0])
        for row, t in zip(lines, shown[1:]):
            row.append(t)
    if not xs:
        return dict(_NOTHING)
    links = [bool(nm.equal(a, b, pr.var)) for a, b in zip(exprs, exprs[1:])]
    gaps = [None if s else _gap(e, pr) for e, s in zip(exprs, same)]
    return {"ok": True, "xs": xs, "problem": truth, "lines": lines, "same": same, "links": links, "gaps": gaps}


def _gap(expr, pr):
    """How far a line is from the problem when that is one number for every x, else None."""
    d = sp.simplify(expr - pr.expr_ev)
    if d.free_symbols or not d.is_real:
        return None
    return _show(abs(d), 3)
