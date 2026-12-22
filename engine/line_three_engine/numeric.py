"""Fast numeric equivalence: sample points, evaluate with mpmath, compare vectors.

The same Sampler is reused by the diagnosis code, which does cheap vector
algebra on term values (for example "difference equals minus one term").
"""
from __future__ import annotations

import random
import zlib
from typing import Dict, List, Optional

import mpmath
import sympy as sp

# Ranges cycled through when drawing sample points for the main variable.
_RANGES = [(-3.0, 3.0), (0.2, 5.0), (-0.95, 0.95), (-10.0, 10.0), (0.05, 2.0), (1.0, 8.0)]
_POS_RANGES = [(0.2, 5.0), (0.05, 2.0), (1.0, 8.0), (-3.0, 3.0), (0.5, 3.0), (-10.0, 10.0)]
N_POINTS = 24
MIN_USABLE = 4
REL_TOL = 1e-7

_LAMBDA_CACHE: Dict[tuple, object] = {}


def real_symbol_map(expr: sp.Basic) -> sp.Basic:
    """Return expr with every plain Symbol replaced by a real one (for diff of Abs etc.)."""
    mapping = {s: sp.Symbol(s.name, real=True) for s in expr.free_symbols if isinstance(s, sp.Symbol)}
    return expr.xreplace(mapping)


def _back(expr: sp.Basic, like: sp.Basic) -> sp.Basic:
    mapping = {sp.Symbol(s.name, real=True): sp.Symbol(s.name) for s in expr.free_symbols
               if isinstance(s, sp.Symbol)}
    return expr.xreplace(mapping)


def safe_doit(expr: sp.Basic) -> sp.Basic:
    """Evaluate Derivative objects with the variable treated as real (so Abs works)."""
    if not expr.has(sp.Derivative):
        return expr
    try:
        r = real_symbol_map(expr)
        return _back(r.doit(), expr)
    except Exception:
        try:
            return expr.doit()
        except Exception:
            return expr


def safe_diff(expr: sp.Basic, var: sp.Symbol) -> sp.Basic:
    expr = safe_doit(expr)
    xr = sp.Symbol(var.name, real=True)
    r = real_symbol_map(expr)
    return _back(sp.diff(r, xr), expr)


def needs_positive(expr: sp.Basic) -> bool:
    if expr.has(sp.log) or expr.has(sp.asin) or expr.has(sp.acos):
        return True
    for p in expr.atoms(sp.Pow):
        if not p.exp.is_integer:
            return True
    return False


class SafePow(sp.Function):
    """A power with a non-numeric exponent, evaluated by _safe_pow."""
    nargs = 2


class SafeExp(sp.Function):
    """exp(), evaluated by _safe_exp."""
    nargs = 1


# natural log of the largest power or exponential worked out at a sample point (about 10^4343);
# values above 1e15 are thrown away anyway, so this only skips points that could never be used
_BIG_LOG = 1.0e4


def _safe_pow(b, e):
    ab = abs(b)
    if ab != 0 and ab != 1 and abs(e) * abs(mpmath.log(ab)) > _BIG_LOG:
        raise OverflowError("power too large to evaluate")
    return b ** e


def _safe_exp(a):
    if abs(a) > _BIG_LOG:
        raise OverflowError("exponential too large to evaluate")
    return mpmath.exp(a)


SAFE_MODULES = [{"SafePow": _safe_pow, "SafeExp": _safe_exp}, "mpmath"]


def guard_powers(expr: sp.Basic) -> sp.Basic:
    """Route powers with a non-numeric exponent and exp() through size checks before mpmath sees them.

    Without this a power tower such as x^x^x^x hangs: at x = 8 it is 8^(8^16777216), and
    mpmath works out integer powers by repeated squaring at a precision that grows with the
    exponent, so one sample point would run for hours."""
    expr = expr.replace(lambda e: e.is_Pow and not e.exp.is_Number, lambda e: SafePow(e.base, e.exp))
    return expr.replace(lambda e: isinstance(e, sp.exp), lambda e: SafeExp(e.args[0]))


def _compile(expr: sp.Basic, syms: tuple):
    key = (expr, syms)
    fn = _LAMBDA_CACHE.get(key)
    if fn is None:
        if len(_LAMBDA_CACHE) > 600:
            _LAMBDA_CACHE.clear()
        fn = sp.lambdify(syms, guard_powers(expr), modules=SAFE_MODULES)
        _LAMBDA_CACHE[key] = fn
    return fn


class Sampler:
    """Deterministic sample points; evaluates expressions into lists (None = unusable)."""

    def __init__(self, var: str = "x", positive: bool = False, n: int = N_POINTS):
        self.var = var
        self.n = n
        self.positive = positive
        ranges = _POS_RANGES if positive else _RANGES
        rnd = random.Random(zlib.crc32(var.encode()) ^ 0x5EED)
        self.points: Dict[str, List[float]] = {}
        pts = []
        for k in range(n):
            lo, hi = ranges[k % len(ranges)]
            pts.append(round(rnd.uniform(lo, hi), 6))
        self.points[var] = pts
        self._cache: Dict[sp.Basic, List[Optional[float]]] = {}

    def _pts_for(self, name: str) -> List[float]:
        if name not in self.points:
            rnd = random.Random(zlib.crc32(name.encode()) ^ 0xC0DE)
            self.points[name] = [round(rnd.uniform(-3.0, 3.0), 6) for _ in range(self.n)]
        return self.points[name]

    def val(self, expr: sp.Basic, dps: Optional[int] = None) -> Optional[List[Optional[float]]]:
        """Values of expr at every sample point; None if it cannot be evaluated at all.

        ``dps`` works the points out with that many digits instead of the usual 15 (not cached)."""
        expr = sp.sympify(expr)
        if dps is None and expr in self._cache:
            return self._cache[expr]
        out: Optional[List[Optional[float]]]
        try:
            if expr.has(sp.Derivative) or expr.has(sp.Integral) or expr.has(sp.Function("f")):
                out = None
            else:
                syms = tuple(sorted(expr.free_symbols, key=lambda s: s.name))
                fn = _compile(expr, syms)
                cols = [self._pts_for(s.name) for s in syms]
                if dps is None:
                    out = [_eval_point(fn, [c[k] for c in cols]) for k in range(self.n)]
                else:
                    with mpmath.workdps(dps):
                        out = [_eval_point(fn, [c[k] for c in cols]) for k in range(self.n)]
        except Exception:
            out = None
        if dps is None:
            self._cache[expr] = out
        return out


def _eval_point(fn, args) -> Optional[float]:
    try:
        v = fn(*[mpmath.mpf(a) for a in args])
        c = complex(v)
    except (ZeroDivisionError, ValueError, OverflowError, TypeError, ArithmeticError):
        return None
    except Exception:
        return None
    if c != c or abs(c) > 1e15:
        return None
    if abs(c.imag) > 1e-9 * (1.0 + abs(c.real)):
        return None
    return c.real


def usable(*vecs) -> List[int]:
    idx = []
    for k in range(len(vecs[0])):
        if all(v[k] is not None for v in vecs):
            idx.append(k)
    return idx


def vec_close(a, b, idx=None) -> Optional[bool]:
    """True/False if comparable at >= MIN_USABLE points, None otherwise."""
    if a is None or b is None:
        return None
    idx = usable(a, b) if idx is None else idx
    if len(idx) < MIN_USABLE:
        return None
    for k in idx:
        if abs(a[k] - b[k]) > REL_TOL * (1.0 + max(abs(a[k]), abs(b[k]))):
            return False
    return True


def vec_sub(a, b):
    return [None if (x is None or y is None) else x - y for x, y in zip(a, b)]


def vec_scale(a, c):
    return [None if x is None else x * c for x in a]


def vec_ratio_const(d, t, idx=None):
    """If d = c * t at every usable point (t not ~0), return c, else None."""
    if d is None or t is None:
        return None
    idx = usable(d, t) if idx is None else idx
    pairs = [(d[k], t[k]) for k in idx if abs(t[k]) > 1e-6]
    if len(pairs) < MIN_USABLE:
        return None
    c = pairs[0][0] / pairs[0][1]
    for dv, tv in pairs:
        if abs(dv - c * tv) > REL_TOL * 10 * (1.0 + abs(dv) + abs(c * tv)):
            return None
    return c


def vec_const(d, idx=None):
    """If d is the same value at every usable point, return it."""
    if d is None:
        return None
    idx = usable(d) if idx is None else idx
    if len(idx) < MIN_USABLE:
        return None
    c = d[idx[0]]
    for k in idx:
        if abs(d[k] - c) > REL_TOL * 10 * (1.0 + abs(c)):
            return None
    return c


def vec_is_zero(d, idx=None) -> bool:
    c = vec_const(d, idx)
    return c is not None and abs(c) <= 1e-8


def equal(a, b, var: str = "x") -> Optional[bool]:
    """Numeric equivalence of two expressions. True / False / None (could not decide)."""
    a = safe_doit(sp.sympify(a))
    b = safe_doit(sp.sympify(b))
    if a == b:
        return True
    if a.has(sp.Derivative) or b.has(sp.Derivative):
        return None
    free = a.free_symbols | b.free_symbols
    if not free:
        return _const_equal(a, b)
    s = Sampler(var, positive=needs_positive(a) or needs_positive(b))
    r = _verdict(s.val(a), s.val(b))
    if r is False:
        # with 15 digits, big terms that cancel can make equal expressions look different, as in
        # an expanded (2x - 3)^12 near x = 1.5: confirm with more digits before saying "different"
        r = _verdict(s.val(a, dps=60), s.val(b, dps=60))
    if r is None:
        return _symbolic_equal(a, b)
    return r


def _verdict(va, vb) -> Optional[bool]:
    r = vec_close(va, vb)
    if r and all(max(abs(va[k]), abs(vb[k])) < 1e-9 for k in usable(va, vb)):
        # every usable point is next to zero (x^2000 inside -1 < x < 1, too big elsewhere):
        # matching there says nothing
        return None
    if r is None and va is not None and vb is not None:
        # a single clear counterexample is enough to say "different"
        for k in usable(va, vb):
            if abs(va[k] - vb[k]) > 1e-4 * (1.0 + max(abs(va[k]), abs(vb[k]))):
                return False
    return r


def _const_equal(a, b) -> Optional[bool]:
    try:
        d = sp.N(a - b, 30)
        if d.is_number and d.is_real is not False:
            scale = 1 + abs(sp.N(a, 30)) if sp.N(a, 30).is_real else 1
            return bool(abs(d) <= 1e-12 * scale)
        if d.is_number:
            return bool(abs(d) <= 1e-12)
    except Exception:
        pass
    return None


# expand, cancel and simplify get very slow on high powers such as (x+1)^400
_MAX_SYMBOLIC_POWER = 40
# exact probe points for high powers: odd denominators, so a wrong line is very unlikely to vanish at all of them
_PROBES = ((sp.Rational(3, 7), sp.Rational(-5, 11), sp.Rational(7, 13)),
           (sp.Rational(-11, 17), sp.Rational(13, 19), sp.Rational(-2, 23)),
           (sp.Rational(17, 29), sp.Rational(-19, 31), sp.Rational(23, 37)))


def _max_power(e: sp.Basic) -> int:
    m = 0
    for p in e.atoms(sp.Pow):
        if p.exp.is_Rational:
            m = max(m, abs(int(p.exp.p)))
    return m


def _exact_points_equal(d: sp.Basic) -> Optional[bool]:
    """For a rational function d: is it zero? Evaluated exactly at fixed rational points."""
    syms = sorted(d.free_symbols, key=lambda s: s.name)
    if not syms or not d.is_rational_function(*syms):
        return None
    zeros = 0
    for probe in _PROBES:
        sub = {s: probe[i % len(probe)] + i for i, s in enumerate(syms)}
        v = d.xreplace(sub)
        if not v.is_Rational:
            continue                        # undefined at this point (division by zero)
        if v != 0:
            return False
        zeros += 1
    return True if zeros >= 2 else None


def _symbolic_equal(a, b) -> Optional[bool]:
    """Bounded symbolic fallback when too few sample points are usable."""
    try:
        d = a - b
        if _max_power(d) > _MAX_SYMBOLIC_POWER or sp.count_ops(d) > 120:
            return _exact_points_equal(d)
        for fn in (sp.expand, sp.cancel, sp.trigsimp):
            if fn(d) == 0:
                return True
        if sp.simplify(d) == 0:
            return True
        return None
    except Exception:
        return None
