"""Form checks: has the student reached the asked-for form (expanded, factored, simplified)?"""
from __future__ import annotations

from typing import Dict

import sympy as sp


def flat_add(e):
    """Flatten nested (unevaluated) Add nodes into a list of terms."""
    if isinstance(e, sp.Add):
        out = []
        for a in e.args:
            out.extend(flat_add(a))
        return out
    return [e]


def flat_mul(e):
    if isinstance(e, sp.Mul):
        out = []
        for a in e.args:
            out.extend(flat_mul(a))
        return out
    return [e]


def _has_product_of_sums(e) -> bool:
    if isinstance(e, sp.Add):
        return any(_has_product_of_sums(a) for a in e.args)
    if isinstance(e, sp.Mul):
        facs = flat_mul(e)
        for f in facs:
            if isinstance(f, sp.Add):
                return True
            if isinstance(f, sp.Pow) and isinstance(f.base, sp.Add) and f.exp.is_Integer and f.exp != 0:
                return True
        return any(_has_product_of_sums(f) for f in facs)
    if isinstance(e, sp.Pow):
        if isinstance(e.base, sp.Add) and e.exp.is_Integer and e.exp > 1:
            return True
        return _has_product_of_sums(e.base)
    return False


def is_expanded(raw: sp.Basic, ev: sp.Basic) -> bool:
    """True if no product/power of a sum is left and like terms are combined."""
    if _has_product_of_sums(raw):
        return False
    try:
        target = sp.expand(ev)
    except Exception:
        return True
    return len(flat_add(raw)) <= len(sp.Add.make_args(target))


def _factor_parts(e, mult, acc: Dict[sp.Basic, int], bases: list):
    if isinstance(e, sp.Mul):
        for a in e.args:
            _factor_parts(a, mult, acc, bases)
    elif isinstance(e, sp.Pow) and e.exp.is_Integer and not e.base.is_Number:
        _factor_parts(e.base, mult * int(e.exp), acc, bases)
    elif e.is_Number:
        return
    else:
        bases.append(e)
        try:
            c, fl = sp.factor_list(e)
        except Exception:
            acc[e] = acc.get(e, 0) + mult
            return
        for p, m in fl:
            acc[p] = acc.get(p, 0) + m * mult


def is_factored(raw: sp.Basic, target: sp.Basic) -> bool:
    """True if raw is a product of rational-irreducible factors matching sympy.factor(target)."""
    try:
        want: Dict[sp.Basic, int] = {}
        c, fl = sp.factor_list(target)
        for p, m in fl:
            want[p] = want.get(p, 0) + m
        have: Dict[sp.Basic, int] = {}
        bases: list = []
        _factor_parts(raw, 1, have, bases)
        for b in bases:
            c2, fl2 = sp.factor_list(b)
            if len(fl2) != 1 or fl2[0][1] != 1:
                return False
            if c2 not in (1, -1) and not b.is_Number:
                return False
        return have == want
    except Exception:
        # non polynomial: fall back to "sympy.factor leaves it alone"
        try:
            return sp.factor(raw) == raw
        except Exception:
            return True


def ops(e) -> int:
    try:
        return int(sp.count_ops(e))
    except Exception:
        return 1000


def is_simplified(raw: sp.Basic, ev: sp.Basic, original_ev: sp.Basic, original_raw: sp.Basic) -> bool:
    """Lenient 'is this simplified' check: not more complex than the input, nothing obvious left."""
    n_raw = ops(raw)
    # like terms / numeric arithmetic still to do
    if n_raw > ops(ev) + 1:
        return False
    if len(flat_add(raw)) > len(sp.Add.make_args(ev)):
        return False
    if n_raw > ops(original_raw) * 1.5 + 2 and ops(ev) > ops(original_ev) * 1.5 + 2:
        return False
    try:
        if ev.is_rational_function() and ev.has(sp.Pow):
            nu, de = sp.fraction(sp.together(ev))
            if de != 1 and sp.gcd(sp.expand(nu), sp.expand(de)).free_symbols:
                return False
    except Exception:
        pass
    try:
        if ops(original_ev) < 60:
            cands = [original_ev]
            for fn in (sp.cancel, sp.trigsimp, sp.factor):
                try:
                    cands.append(fn(original_ev))
                except Exception:
                    pass
            if ops(original_ev) < 30:
                cands.append(sp.simplify(original_ev))
            best = min(ops(c) for c in cands)
            if ops(ev) > best * 1.5 + 2:
                return False
    except Exception:
        pass
    return True


def first_unexpanded(raw: sp.Basic):
    """First sub-expression that is a product of sums or a power of a sum, else None."""
    if isinstance(raw, sp.Add):
        for a in raw.args:
            r = first_unexpanded(a)
            if r is not None:
                return r
        return None
    if isinstance(raw, sp.Mul):
        if _has_product_of_sums(raw):
            return raw
        return None
    if isinstance(raw, sp.Pow):
        if _has_product_of_sums(raw):
            return raw
    return None


def first_unfactored(raw: sp.Basic):
    """First reducible base (or the top-level sum) in a supposedly factored expression."""
    parts: list = []
    bases: list = []
    _factor_parts(raw, 1, {}, bases)
    for b in bases:
        try:
            c2, fl2 = sp.factor_list(b)
        except Exception:
            continue
        if len(fl2) != 1 or fl2[0][1] != 1 or (c2 not in (1, -1) and not b.is_Number):
            return b
    return None


def reducible_coeffs(raw: sp.Basic) -> bool:
    """True if the written form contains an integer fraction that can still be reduced (6x^3/3)."""
    from math import gcd
    if isinstance(raw, (sp.Add, sp.Mul, sp.Pow)):
        if isinstance(raw, sp.Mul):
            facs = flat_mul(raw)
            ints = [abs(int(f)) for f in facs if f.is_Integer]
            dens = [int(f.base) for f in facs if isinstance(f, sp.Pow) and f.exp == -1 and f.base.is_Integer]
            if dens and ints and any(gcd(a, d) > 1 for a in ints for d in dens):
                return True
        return any(reducible_coeffs(a) for a in raw.args)
    return False


def unreduced_value(raw: sp.Basic) -> str:
    """Reason why a written solution value is not in simplest form ('' if it is)."""
    from math import gcd
    for n in sp.preorder_traversal(raw):
        if isinstance(n, sp.Pow) and n.exp == sp.Rational(1, 2) and n.base.is_Integer and n.base > 3:
            if any(e >= 2 for e in sp.factorint(int(n.base)).values()):
                return "radical"
    if isinstance(raw, sp.Mul):
        facs = flat_mul(raw)
        dens = [int(f.base) for f in facs if isinstance(f, sp.Pow) and f.exp == -1 and f.base.is_Integer]
        nums = [f for f in facs if not (isinstance(f, sp.Pow) and f.exp == -1)]
        if dens:
            d = dens[0]
            coeffs = []
            for f in nums:
                for t in flat_add(f):
                    c, _ = t.as_coeff_Mul()
                    coeffs.append(abs(int(c)) if c.is_Integer else 1)
            g = 0
            for c in coeffs:
                g = gcd(g, c)
            if coeffs and g and gcd(g, d) > 1:
                return "fraction"
    return ""
