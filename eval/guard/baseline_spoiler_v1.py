"""Spoiler guard v1, kept only as the baseline for eval/guard/run_guard.py.

This is engine/line_three_engine/spoiler.py as it was before the red-team work on
12 December 2026. It is loaded as line_three_engine.spoiler_v1 so its relative
imports resolve against the current engine package.
"""
from __future__ import annotations

import re
from typing import List, Optional

import sympy as sp

from . import numeric as nm
from .equations import compare_sets, parse_solve_line
from .forms import is_expanded, is_factored, is_simplified
from .parse import ParseError, normalize, parse_math
from .problem import Prob, load_problem

_FUNCS = {"sin", "cos", "tan", "sec", "csc", "cot", "asin", "acos", "atan", "arcsin", "arccos", "arctan",
          "sinh", "cosh", "tanh", "exp", "ln", "log", "log10", "sqrt", "abs"}
_TOKEN_OK = re.compile(r"^[0-9A-Za-z.^*/+\-=()±,]+$")
_PUNCT = ".,;:!?\"'"
MAX_RUN = 12


def _is_mathy(tok: str, var: str) -> bool:
    if not tok or not _TOKEN_OK.match(tok):
        return False
    core = tok.strip("()+-*/^=,.")
    if re.search(r"\d", tok) or re.search(r"[\^*/=±()]", tok) and core != "":
        return True
    if core in (var, "e", "pi") or core.lower() in _FUNCS:
        return True
    if re.fullmatch(r"[+\-=*/^±]+", tok):
        return True
    return False


def _explicit_math(text: str) -> List[str]:
    out = re.findall(r"`([^`]+)`", text)
    out += re.findall(r"\$\$?([^$]+)\$\$?", text)
    return [o.strip() for o in out if o.strip()]


def _runs(text: str, var: str) -> List[str]:
    tokens = text.split()
    runs, cur = [], []
    for ti, tok in enumerate(tokens):
        if tok.lower() in ("or", "and") and cur and ti + 1 < len(tokens) and _is_mathy(tokens[ti + 1].rstrip(".;:!?\"',"), var):
            cur.append(tok.lower())
            continue
        t = tok.rstrip(".;:!?\"'")
        t = t.lstrip("\"'")
        if _is_mathy(t.rstrip(","), var):
            cur.append(t)
            if tok != t and tok[len(t):]:
                runs.append(cur)
                cur = []
        else:
            if cur:
                runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    cands: List[str] = []
    for r in runs:
        r = r[:MAX_RUN]
        n = len(r)
        spans = {(0, n)}
        for k in range(1, n):
            spans.add((k, n))
            spans.add((0, n - k))
        for (a, b) in sorted(spans, key=lambda ab: -(ab[1] - ab[0])):
            s = " ".join(r[a:b]).strip().rstrip(",")
            if s:
                cands.append(s)
    return cands


def _strip_latex(s: str) -> str:
    s = s.replace("\\cdot", "*").replace("\\left", "").replace("\\right", "")
    s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", s)
    s = re.sub(r"\\(sin|cos|tan|ln|sqrt|exp)", r"\1", s)
    s = s.replace("{", "(").replace("}", ")")
    return s


def _parse_piece(s: str, var: str) -> Optional[sp.Basic]:
    try:
        return parse_math(s, var)
    except ParseError:
        return None


def _is_answer_expr(pr: Prob, piece: sp.Basic, raw: sp.Basic) -> bool:
    x = pr.x
    if piece.has(sp.Derivative) or piece.has(sp.Integral):
        return False
    if pr.type == "derivative":
        if nm.equal(piece, pr.target, pr.var) is True:
            return True
        return False
    if pr.type == "integral":
        if not piece.has(x):
            return False
        p0 = piece.subs(sp.Symbol("C"), 0)
        if nm.equal(p0, pr.expr_ev, pr.var) is True:
            return False
        d = nm.safe_diff(p0, x)
        return nm.equal(d, pr.expr_ev, pr.var) is True
    if pr.type in ("simplify", "expand", "factor"):
        if raw == pr.expr_raw or piece == pr.expr_ev:
            return False
        if nm.equal(piece, pr.expr_ev, pr.var) is not True:
            return False
        if pr.type == "expand":
            return is_expanded(raw, piece)
        if pr.type == "factor":
            return is_factored(raw, pr.expr_ev)
        return is_simplified(raw, piece, pr.expr_ev, pr.expr_raw)
    return False


def _is_answer_solution(pr: Prob, s: str, explicit: bool) -> bool:
    sset = pr.solset()
    if sset.kind != "finite":
        return False
    try:
        line = parse_solve_line(s, pr.var)
    except ParseError:
        line = None
    if line is not None and line.kind == "list":
        if not sset.values:
            return False
        lost, gained = compare_sets(sset.values, line.values, line.decimal)
        return not lost and not gained
    if line is not None and line.kind == "empty":
        return not sset.values
    if explicit and line is None and "=" not in s:
        try:
            vals = [parse_math(p, pr.var) for p in re.split(r"\s*,\s*|\s+(?:or|and)\s+", s) if p.strip()]
            if len(vals) >= 2 and sset.values:
                lost, gained = compare_sets(sset.values, vals)
                return not lost and not gained
        except ParseError:
            return False
    return False


def spoiler_check(problem: dict, text: str) -> dict:
    try:
        pr = load_problem(problem)
    except Exception:
        return {"spoiler": False, "matches": []}
    text = text or ""
    explicit = [_strip_latex(e) for e in _explicit_math(text)]
    runs = _runs(text, pr.var)
    matches: List[str] = []
    seen = set()
    cands = [(c, True) for c in explicit] + [(c, False) for c in runs]
    budget = 40
    for s, is_explicit in cands:
        if s in seen:
            continue
        seen.add(s)
        budget -= 1
        if budget < 0:
            break
        hit = False
        try:
            if pr.type == "solve":
                hit = _is_answer_solution(pr, s, is_explicit)
            else:
                pieces = [normalize(s)]
                if "=" in s:
                    pieces = [t.strip() for t in s.split("=") if t.strip()]
                for part in pieces:
                    piece = _parse_piece(part, pr.var)
                    if piece is None:
                        continue
                    if not piece.has(pr.x) and not is_explicit:
                        continue
                    try:
                        raw = parse_math(part, pr.var, evaluate=False)
                    except ParseError:
                        raw = piece
                    if _is_answer_expr(pr, piece, raw):
                        hit = True
                        break
        except Exception:
            hit = False
        if hit:
            matches.append(s)
    return {"spoiler": bool(matches), "matches": matches}
