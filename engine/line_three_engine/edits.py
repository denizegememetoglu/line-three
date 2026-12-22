"""Single-edit explanations: undo ONE local slip in the line the student wrote.

The student's line is read in its written form (unevaluated tree). Every number,
every term of every sum and every sum as a whole becomes a parameter of one
compiled function. Then, for each parameter in turn, we ask: is there one change
(a number replaced, a term negated, a term inserted) after which the line equals
what it should be (the previous line's value, or a line that keeps all earlier
solutions of an equation)? That is a general mathematical test: it does not know
about problems, only about what one slip of each kind does to a written line.

Kinds of edit:

* ``sign``: one term of a sum has the wrong sign (``x - 5x`` should be ``x + 5x``),
  or a whole bracket does.
* ``num``: one number is off (``(x - 4)(x + 1)`` should be ``(x - 3)(x + 1)``).
* ``drop``: a term is missing from a sum (``2x^3 + 2x^2 - 3`` lacks ``6x``).

The module only returns what happened and where; ``diagnose`` turns it into a Diag.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import List, Optional, Sequence, Tuple

import sympy as sp

from . import numeric as nm

MAX_NUMS = 14
MAX_ADDS = 8
MAX_ARGS = 24


@dataclass
class Edit:
    kind: str                 # "sign" | "num" | "drop"
    focus: sp.Basic           # term / bracket / number's neighbourhood in the written line
    old: Optional[sp.Basic] = None
    new: Optional[sp.Basic] = None
    uncombined: bool = False  # for "drop": the sum still has like terms (an expansion line)
    whole: bool = False       # for "sign": the whole bracket changes sign
    delta: float = 0.0        # size of the change (for ranking)


class _Reg:
    def __init__(self):
        self.nums: list = []      # (param, value, (term, sum node) or None)
        self.mults: List[Tuple[sp.Symbol, sp.Basic, sp.Basic, int]] = []  # (param, term, add node, idx)
        self.holes: List[Tuple[sp.Symbol, sp.Basic]] = []               # (param, add node)
        self.node_mults: dict = {}                                       # add node id -> [mult idx]


def _build(node: sp.Basic, reg: _Reg, parent: Optional[tuple] = None, in_exp: bool = False) -> sp.Basic:
    """``parent`` is (nearest sum term, that sum) or None at the top."""
    if node.is_Number:
        if in_exp or node.is_Float or node in (-1, 0) or len(reg.nums) >= MAX_NUMS or isinstance(node, sp.Rational) and not node.is_Integer:
            return node
        s = sp.Symbol(f"ps{len(reg.nums)}")
        reg.nums.append((s, node, parent))
        return s
    if node.is_Atom:
        return node
    if isinstance(node, sp.Add):
        if len(node.args) > MAX_ARGS or len(reg.holes) >= MAX_ADDS:
            return node
        new = []
        ids = []
        for i, a in enumerate(node.args):
            ba = _build(a, reg, (a, node))
            m = sp.Symbol(f"pm{len(reg.mults)}")
            ids.append(len(reg.mults))
            reg.mults.append((m, a, node, i))
            new.append(sp.Mul(m, ba, evaluate=False))
        h = sp.Symbol(f"ph{len(reg.holes)}")
        reg.node_mults[len(reg.holes)] = ids
        reg.holes.append((h, node))
        return sp.Add(*new, h, evaluate=False)
    if isinstance(node, sp.Pow):
        b, e = node.args
        return sp.Pow(_build(b, reg, parent, in_exp), _build(e, reg, parent, True), evaluate=False)
    if isinstance(node, sp.Mul):
        return sp.Mul(*[_build(a, reg, parent, in_exp) for a in node.args], evaluate=False)
    try:
        return node.func(*[_build(a, reg, parent, in_exp) for a in node.args])
    except Exception:
        return node


def _to_float(v) -> Optional[float]:
    try:
        if isinstance(v, complex):
            if abs(v.imag) > 1e-9 * (1.0 + abs(v.real)):
                return None
            v = v.real
        v = float(v)
    except Exception:
        return None
    if v != v or abs(v) > 1e12:
        return None
    return v


class _Fn:
    """Compiled parametrised line with the default (as written) parameters."""

    def __init__(self, expr: sp.Basic, reg: _Reg, var: sp.Symbol):
        self.reg = reg
        self.var = var
        self.nn, self.nm, self.nh = len(reg.nums), len(reg.mults), len(reg.holes)
        syms = [var] + [s for s, _, _ in reg.nums] + [m for m, *_ in reg.mults] + [h for h, _ in reg.holes]
        self.default = ([float(v) for _, v, _ in reg.nums] + [1.0] * self.nm + [0.0] * self.nh)
        self.fn = None
        self.fn_mp = None
        try:
            self.fn = sp.lambdify(syms, expr, modules="math")
        except Exception:
            self.fn = None
        self._expr, self._syms = expr, syms

    def _mp(self):
        if self.fn_mp is None:
            self.fn_mp = sp.lambdify(self._syms, nm.guard_powers(self._expr), modules=nm.SAFE_MODULES)
        return self.fn_mp

    def eval(self, xs: Sequence, params: List[float]) -> List[Optional[float]]:
        out: List[Optional[float]] = []
        fn = self.fn
        bad = 0
        for xv in xs:
            v = None
            if fn is not None:
                try:
                    v = _to_float(fn(xv, *params))
                except Exception:
                    v = None
            if v is None:
                bad += 1
            out.append(v)
        if fn is None or bad == len(xs):
            # math failed everywhere (unsupported function name or domain): try mpmath once
            try:
                import mpmath
                fm = self._mp()
                out = []
                for xv in xs:
                    try:
                        out.append(_to_float(complex(fm(mpmath.mpf(xv), *[mpmath.mpf(p) for p in params]))))
                    except Exception:
                        out.append(None)
            except Exception:
                return [None] * len(xs)
        return out


def _close(a: Sequence[Optional[float]], b: Sequence[Optional[float]], need: int = 4) -> bool:
    n = 0
    for u, v in zip(a, b):
        if u is None or v is None:
            continue
        if abs(u - v) > 1e-7 * (1.0 + max(abs(u), abs(v))):
            return False
        n += 1
    return n >= need


def _nice(v: float) -> Optional[sp.Rational]:
    if v != v or abs(v) > 1e6:
        return None
    f = Fraction(v).limit_denominator(12)
    if abs(float(f) - v) > 1e-6 * (1 + abs(v)):
        return None
    return sp.Rational(f.numerator, f.denominator)


def _monomial_sig(t: sp.Basic, var: sp.Symbol):
    try:
        return t.as_independent(var)[1]
    except Exception:
        return t


def _term_focus(reg: _Reg, idx: int) -> sp.Basic:
    return reg.mults[idx][1]


def _num_focus(ctx, value: sp.Basic, var: sp.Symbol, top: Optional[sp.Basic] = None) -> sp.Basic:
    if ctx is None:
        return value
    term, node = ctx
    if not term.has(var) and top is not None and node != top:
        return node
    return term


@dataclass
class Target:
    xs: List[float]
    want: List[float]


def value_target(var: str, ev: sp.Basic, bad: sp.Basic, x: sp.Symbol) -> Optional[Target]:
    """Target for "the line should equal ev" at sample points where ev is defined."""
    s = nm.Sampler(var, positive=nm.needs_positive(ev) or nm.needs_positive(bad))
    v = s.val(ev)
    if v is None:
        return None
    xs, want = [], []
    for p, w in zip(s.points[var], v):
        if w is not None:
            xs.append(p)
            want.append(w)
    if len(xs) < 5:
        return None
    return Target(xs, want)


def root_target(roots: Sequence[sp.Basic]) -> Optional[Target]:
    """Target for "F(root) = 0 for every root of the previous equation"."""
    xs = []
    for r in roots:
        try:
            xs.append(float(sp.N(r, 15)))
        except Exception:
            return None
    if not xs or len(xs) > 6:
        return None
    return Target(xs, [0.0] * len(xs))


class Searcher:
    def __init__(self, bad_raw: sp.Basic, x: sp.Symbol, target: Target, tol_pts: int = 1):
        self.x = x
        self.target = target
        self.reg = _Reg()
        self.bad = bad_raw
        expr = _build(bad_raw, self.reg)
        self.fn = _Fn(expr, self.reg, x)
        self.need = min(4, len(target.xs)) if len(target.xs) < 4 else 4
        self.zero_mode = all(w == 0.0 for w in target.want)

    # -- helpers ---------------------------------------------------------
    def _vals(self, params):
        return self.fn.eval(self.target.xs, params)

    def _matches(self, params) -> bool:
        return _close(self._vals(params), self.target.want, self.need)

    def base_ok(self) -> bool:
        return self._matches(self.fn.default)

    # -- the three edit families ----------------------------------------
    def sign_edits(self, base=None) -> List[Edit]:
        out = []
        reg, fn = self.reg, self.fn
        base = base or fn.default
        for i, (m, term, node, idx) in enumerate(reg.mults):
            p = list(base)
            p[fn.nn + i] = -1.0
            if self._matches(p):
                out.append(Edit("sign", term))
        # a whole bracket changes sign
        for k, (h, node) in enumerate(reg.holes):
            ids = reg.node_mults[k]
            if len(ids) < 2:
                continue
            p = list(base)
            for i in ids:
                p[fn.nn + i] = -1.0
            if self._matches(p):
                out.append(Edit("sign", node, whole=True))
        return out

    def num_edits(self, base=None) -> List[Edit]:
        out = []
        reg, fn = self.reg, self.fn
        base = base or fn.default
        xs, want = self.target.xs, self.target.want
        for j, (s, val, parent) in enumerate(reg.nums):
            L = float(val)
            # secant: the line is linear in most parameters
            pa, pb = list(fn.default), list(fn.default)
            pa[j], pb[j] = L + 1.0, L + 2.0
            ga, gb = self._vals(pa), self._vals(pb)
            cands = []
            ks = []
            for k in range(len(xs)):
                if ga[k] is None or gb[k] is None:
                    continue
                den = gb[k] - ga[k]
                if abs(den) < 1e-9:
                    continue
                ks.append((L + 1.0) + (want[k] - ga[k]) / den)
            if len(ks) >= 3 and max(ks) - min(ks) < 1e-6 * (1 + abs(ks[0])):
                cands.append(sum(ks) / len(ks))
            for c in (L + 1, L - 1, -L, L + 2, L - 2, 2 * L, L / 2.0):
                cands.append(c)
            for c in cands:
                if abs(c - L) < 1e-9:
                    continue
                nv = _nice(c)
                if nv is None:
                    continue
                p = list(base)
                p[j] = float(nv)
                if self._matches(p):
                    out.append(Edit("num", _num_focus(parent, val, self.x, self.bad), old=val, new=nv, delta=abs(float(nv) - L)))
                    break
        return out

    def two_edits(self) -> Optional[Edit]:
        """Two slips in one line: undo one candidate edit, then look for a single edit that finishes the job.
        The dominant slip (a sign before a number) is returned."""
        reg, fn = self.reg, self.fn
        firsts = []   # (kind, focus, params)
        for i, (m, term, node, idx) in enumerate(reg.mults):
            p = list(fn.default)
            p[fn.nn + i] = -1.0
            firsts.append(("sign", term, p, i))
        for j, (s, val, ctx) in enumerate(reg.nums):
            L = float(val)
            for c in (L + 1, L - 1):
                if c != 0:
                    p = list(fn.default)
                    p[j] = c
                    firsts.append(("num", _num_focus(ctx, val, self.x, self.bad), p, j))
        best = None
        for kind, focus, p, k in firsts:
            if self._matches(p):
                continue
            for e2 in self.sign_edits(p):
                if e2.focus is focus or (kind == "sign" and e2.focus == focus):
                    continue
                pick = Edit("sign", e2.focus if kind == "num" else focus, whole=e2.whole if kind == "num" else False)
                return pick
            if kind == "sign":
                for e2 in self.num_edits(p):
                    best = best or Edit("sign", focus)
            else:
                for e2 in self.num_edits(p):
                    if e2.old is not None and e2.focus is not focus and best is None:
                        best = Edit("num", focus, old=e2.old, new=e2.new, delta=2)
        return best

    def drop_edits(self) -> List[Edit]:
        out = []
        reg, fn = self.reg, self.fn
        xs, want = self.target.xs, self.target.want
        if self.zero_mode:
            return out
        base = self._vals(fn.default)
        for k, (h, node) in enumerate(reg.holes):
            p = list(fn.default)
            p[fn.nn + fn.nm + k] = 1.0
            with_h = self._vals(p)
            t_vals = []
            for i in range(len(xs)):
                if base[i] is None or with_h[i] is None:
                    t_vals.append(None)
                    continue
                d = with_h[i] - base[i]
                if abs(d) < 1e-9:
                    t_vals.append(None)
                    continue
                t_vals.append((want[i] - base[i]) / d)
            good = [i for i, t in enumerate(t_vals) if t is not None]
            if len(good) < 4:
                continue
            term = self._fit_term(xs, t_vals)
            if term is None:
                continue
            # verify exactly with the fitted term
            tf = sp.lambdify(self.x, term, modules="math")
            ok = 0
            bad_pt = False
            for i in good:
                try:
                    tv = _to_float(tf(xs[i]))
                except Exception:
                    tv = None
                if tv is None:
                    continue
                if abs(tv - t_vals[i]) > 1e-7 * (1 + abs(tv)):
                    bad_pt = True
                    break
                ok += 1
            if bad_pt or ok < 4:
                continue
            sigs = [_monomial_sig(a, self.x) for a in node.args]
            uncombined = len(set(sigs)) < len(sigs)
            tsig = _monomial_sig(term, self.x)
            same_sig = tsig in sigs
            out.append(Edit("drop", node, new=term, uncombined=uncombined, whole=same_sig))
        return out

    def _fit_term(self, xs, t_vals) -> Optional[sp.Basic]:
        x = self.x
        for k in (0, 1, 2, 3, -1, -2, 4):
            ratios = []
            for xv, t in zip(xs, t_vals):
                if t is None or abs(xv) < 1e-9:
                    continue
                ratios.append(t / (xv ** k))
            if len(ratios) < 4:
                continue
            c = sum(ratios) / len(ratios)
            if max(abs(r - c) for r in ratios) > 1e-6 * (1 + abs(c)):
                continue
            nv = _nice(c)
            if nv is None or nv == 0:
                continue
            return nv * x ** k
        return None


def best_edit(bad_raw: sp.Basic, x: sp.Symbol, target: Target, allow_drop: bool = True,
              max_delta: float = 1e9) -> Optional[Edit]:
    """The single most plausible edit that makes ``bad_raw`` meet ``target``, or None."""
    try:
        s = Searcher(bad_raw, x, target)
        if s.base_ok():
            return None
        signs = s.sign_edits()
        nums = [n for n in s.num_edits() if n.delta <= max_delta]
        drops = s.drop_edits() if allow_drop else []
    except Exception:
        return None
    if signs:
        # a single term negated beats a whole-bracket negation
        signs.sort(key=lambda e: e.whole)
        return signs[0]
    if drops and nums:
        d = drops[0]
        if d.whole:
            return sorted(nums, key=lambda e: e.delta)[0]
        return d
    if nums:
        return sorted(nums, key=lambda e: e.delta)[0]
    if drops:
        d = drops[0]
        if d.whole and not d.uncombined:
            return None
        return d
    return None


def best_two_edits(bad_raw: sp.Basic, x: sp.Symbol, target: Target) -> Optional[Edit]:
    """Explain a line with two slips by its dominant one (sign before number)."""
    try:
        if len(target.xs) > 10:
            idx = list(range(0, len(target.xs), max(1, len(target.xs) // 10)))[:10]
            target = Target([target.xs[i] for i in idx], [target.want[i] for i in idx])
        s = Searcher(bad_raw, x, target)
        if s.base_ok():
            return None
        return s.two_edits()
    except Exception:
        return None
