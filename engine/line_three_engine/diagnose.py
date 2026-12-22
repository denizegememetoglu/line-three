"""Diagnosis: given an invalid line, find which known mistake explains it.

Every hypothesis is a concrete symbolic/numeric test:

* Rule slips (derivatives, antiderivatives) are found by *error injection*: a
  small recursive differentiator/integrator produces the correct result plus every
  variant with exactly one deviation (power rule slip, missing chain factor, ...).
  If the student's line matches a variant, that variant's site is the diagnosis.
* Algebra slips (sign, dropped term, distribution, exponents, fractions,
  arithmetic) are tested against the previous valid line using vectors of
  sampled values, so "difference equals minus one term" costs almost nothing.

The words shown to the student are written in hints.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import sympy as sp

from . import edits as ed
from . import numeric as nm
from .forms import flat_add, flat_mul
from .printer import fmt

GENERIC_SLIPS = ("arithmetic_slip", "sign_error", "exponent_rule_error", "fraction_error", "distribution_error")


@dataclass
class Diag:
    type: str
    confidence: float
    focus: str
    explanation: str
    site: Optional[str] = None
    ctx: dict = field(default_factory=dict)

    label: str = ""

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "label": self.label,
            "confidence": round(float(self.confidence), 2),
            "explanation": self.explanation.replace("`", ""),
            "explanation_marked": self.explanation,
            "focus": self.focus,
        }


def make(type_: str, conf: float, focus, site: Optional[str] = None, wrong=None, outer=None) -> Diag:
    f = fmt(focus) if not isinstance(focus, str) else focus
    w = fmt(wrong) if wrong is not None and not isinstance(wrong, str) else (wrong or "")
    o = outer or f
    return Diag(type_, conf, f, "", site, {"wrong": w, "outer": o})


# --------------------------------------------------------------------------
# Derivative variants (single injected error)
# --------------------------------------------------------------------------
Meta = dict
VarList = List[Tuple[sp.Basic, Meta]]


def _m(type_, site, focus, wrong=None, outer=None) -> Meta:
    return {"type": type_, "site": site, "focus": focus, "wrong": wrong, "outer": outer}


def _prod(items):
    return sp.Mul(*items)


def _dv_outer(f: sp.Basic, x):
    """Outer derivative table: returns (u, F'(u), [(wrong F'(u), type, site)], is_explog, name)."""
    u = f.args[0]
    if isinstance(f, sp.sin):
        return u, sp.cos(u), [(-sp.cos(u), "trig_derivative_error", "sign"), (sp.sin(u), "trig_derivative_error", "kept"),
                              (-sp.sin(u), "trig_derivative_error", "kept")], False, "sin"
    if isinstance(f, sp.cos):
        return u, -sp.sin(u), [(sp.sin(u), "trig_derivative_error", "sign"), (sp.cos(u), "trig_derivative_error", "kept"),
                               (-sp.cos(u), "trig_derivative_error", "kept")], False, "cos"
    if isinstance(f, sp.tan):
        return u, sp.sec(u) ** 2, [(sp.sec(u), "trig_derivative_error", "square"), (-sp.sec(u) ** 2, "trig_derivative_error", "sign"),
                                   (sp.tan(u), "trig_derivative_error", "kept"),
                                   (sp.sec(u) * sp.tan(u), "trig_derivative_error", "kept")], False, "tan"
    if isinstance(f, sp.sec):
        return u, sp.sec(u) * sp.tan(u), [(-sp.sec(u) * sp.tan(u), "trig_derivative_error", "sign"),
                                          (sp.sec(u) ** 2, "trig_derivative_error", "kept")], False, "sec"
    if isinstance(f, sp.csc):
        return u, -sp.csc(u) * sp.cot(u), [(sp.csc(u) * sp.cot(u), "trig_derivative_error", "sign")], False, "csc"
    if isinstance(f, sp.cot):
        return u, -sp.csc(u) ** 2, [(sp.csc(u) ** 2, "trig_derivative_error", "sign"), (-sp.csc(u), "trig_derivative_error", "kept")], False, "cot"
    if isinstance(f, sp.exp):
        return u, sp.exp(u), [(u * sp.exp(u - 1), "exp_log_error", "power")], True, "e^"
    if isinstance(f, sp.log) and len(f.args) == 1:
        return u, 1 / u, [(sp.Integer(1), "exp_log_error", "one"), (u, "exp_log_error", "inv"),
                          (1 / u ** 2, "exp_log_error", "sq")], True, "ln"
    t = sp.Dummy("t")
    try:
        fp = sp.diff(type(f)(t), t).subs(t, u)
    except Exception:
        return u, None, [], False, type(f).__name__
    return u, fp, [], False, type(f).__name__


def dv(f: sp.Basic, x: sp.Symbol) -> Tuple[sp.Basic, VarList]:
    """Correct derivative of f plus variants that each contain exactly one slip."""
    if not f.has(x):
        return sp.Integer(0), []
    if f == x:
        return sp.Integer(1), []
    if isinstance(f, sp.Add):
        parts = [dv(a, x) for a in f.args]
        vs: VarList = []
        per_term: list = []
        for i, (a, (c, sub)) in enumerate(zip(f.args, parts)):
            rest = sp.Add(*[p[0] for j, p in enumerate(parts) if j != i])
            tv = [(e, m) for e, m in sub]
            if a == x:
                tv.append((x, _m("power_rule_error", "exp", a, x)))
            per_term.append(tv)
            for e, m in tv:
                vs.append((rest + e, m))
            if c != 0:
                vs.append((rest - c, _m("sign_error", "dsign", a)))
        vs.extend(_combo_variants(parts, per_term))
        return sp.Add(*[p[0] for p in parts]), vs
    if isinstance(f, sp.Mul):
        consts = [a for a in f.args if not a.has(x)]
        deps = [a for a in f.args if a.has(x)]
        k = _prod(consts)
        negp = [a for a in deps if isinstance(a, sp.Pow) and a.exp.is_negative]
        if negp:
            return _dv_quotient(f, k, [a for a in deps if a not in negp], [sp.Pow(a.base, -a.exp) for a in negp], x)
        if len(deps) == 1:
            c, sub = dv(deps[0], x)
            vs = []
            for e, m in sub:
                m2 = dict(m)
                if m.get("focus") == deps[0] and k != 1:
                    m2["focus"] = f
                    if m.get("wrong") is not None:
                        m2["wrong"] = k * m["wrong"]
                vs.append((k * e, m2))
            if deps[0] == x and k != 1:
                vs.append((k * x, _m("power_rule_error", "exp", f, k * x)))
            return k * c, vs
        return _dv_product(f, k, deps, x)
    if isinstance(f, sp.Pow):
        b, n = f.args
        if not n.has(x):
            c, sub = dv(b, x)
            vs = [(n * b ** (n - 1) * e, m) for e, m in sub]
            wrongs = [(n * b ** n, "exp"), (b ** (n - 1), "coef"), (n * b ** (n + 1), "raised")]
            if n != -1:
                wrongs.append((b ** (n + 1) / (n + 1), "integrated"))
            for w, site in wrongs:
                vs.append((w * c, _m("power_rule_error", site, f, w * c)))
            if b != x:
                vs.append((n * b ** (n - 1), _m("missing_chain_rule", "pow", b, outer="the power")))
            return n * b ** (n - 1) * c, vs
        if not b.has(x):
            c, sub = dv(n, x)
            lnb = sp.log(b)
            vs = [(f * lnb * e, m) for e, m in sub]
            vs.append((f * c, _m("exp_log_error", "nolog", f)))
            vs.append((n * b ** (n - 1) * c, _m("exp_log_error", "power", f)))
            if n != x:
                vs.append((f * lnb, _m("exp_log_error", "chain", n)))
            return f * lnb * c, vs
        return sp.diff(f, x), []
    if isinstance(f, sp.Function) and len(f.args) >= 1:
        u, fp, wrongs, explog, name = _dv_outer(f, x)
        c, sub = dv(u, x)
        if fp is None:
            return sp.diff(f, x), []
        vs = [(fp * e, m) for e, m in sub]
        for w, typ, site in wrongs:
            vs.append((w * c, _m(typ, site, f, w * c, outer=name)))
            if explog and u != x:
                vs.append((w, _m(typ, site, f, w, outer=name)))
        if u != x:
            if explog:
                vs.append((fp, _m("exp_log_error", "chain", u, outer=name)))
            else:
                vs.append((fp, _m("missing_chain_rule", "fn", u, outer=name)))
        return fp * c, vs
    return sp.diff(f, x), []


def _combo_variants(parts, per_term) -> VarList:
    """The same kind of slip repeated in several terms of a sum (e.g. exponent not lowered twice)."""
    groups: Dict[tuple, dict] = {}
    for i, tv in enumerate(per_term):
        for e, m in tv:
            key = (m["type"], m["site"])
            groups.setdefault(key, {}).setdefault(i, (e, m))
    out: VarList = []
    for key, members in groups.items():
        if len(members) < 2 or key[1] == "dsign":
            continue
        idx = sorted(members)[:5]
        for mask in range(1, 1 << len(idx)):
            chosen = [idx[b] for b in range(len(idx)) if mask >> b & 1]
            if len(chosen) < 2:
                continue
            total = sp.Add(*[members[i][0] if i in chosen else parts[i][0] for i in range(len(parts))])
            out.append((total, dict(members[chosen[0]][1])))
    return out


def _dv_product(f, k, deps, x):
    ds = [dv(a, x) for a in deps]
    n = len(deps)
    terms = []
    for i in range(n):
        terms.append(ds[i][0] * _prod([deps[j] for j in range(n) if j != i]))
    correct = k * sp.Add(*terms)
    focus = _prod(deps)
    vs: VarList = []
    for i, (_, sub) in enumerate(ds):
        for e, m in sub:
            rest = [terms[j] for j in range(n) if j != i]
            t_i = e * _prod([deps[j] for j in range(n) if j != i])
            vs.append((k * (sp.Add(*rest) + t_i), m))
    vs.append((k * _prod([d[0] for d in ds]), _m("product_rule_error", "primes", focus)))
    for i in range(n):
        vs.append((k * terms[i], _m("product_rule_error", "one", focus)))
    if n == 2:
        vs.append((k * (terms[0] - terms[1]), _m("product_rule_error", "minus", focus)))
        vs.append((k * (terms[1] - terms[0]), _m("product_rule_error", "minus", focus)))
    return correct, vs


def _dv_quotient(f, k, num_f, den_f, x):
    N, Dn = _prod(num_f), _prod(den_f)
    dN, subN = dv(N, x) if N.has(x) else (sp.Integer(0), [])
    dD, subD = dv(Dn, x)
    correct = k * (dN * Dn - N * dD) / Dn ** 2
    focus = f / k if k != 1 else f
    vs: VarList = []
    for e, m in subN:
        vs.append((k * (e * Dn - N * dD) / Dn ** 2, m))
    for e, m in subD:
        vs.append((k * (dN * Dn - N * e) / Dn ** 2, m))
    qm = _m("quotient_rule_error", None, focus)
    vs.append((k * (N * dD - dN * Dn) / Dn ** 2, qm))
    vs.append((k * (dN * Dn - N * dD) / Dn, qm))
    vs.append((k * (dN * Dn + N * dD) / Dn ** 2, qm))
    if dD != 0:
        vs.append((k * dN / dD, qm))
    vs.append((k * (dN * Dn - dD) / Dn ** 2, qm))
    return correct, vs


# --------------------------------------------------------------------------
# Integration variants
# --------------------------------------------------------------------------

def _linear(u, x):
    """If u = a*x + b with numeric a, return a, else None."""
    try:
        a = sp.diff(u, x)
        if a.has(x) or a == 0:
            return None
        if sp.expand(u - a * x).has(x):
            return None
        return a
    except Exception:
        return None


def _swap_trig(e: sp.Basic) -> sp.Basic:
    return e.replace(lambda n: isinstance(n, (sp.sin, sp.cos)),
                     lambda n: sp.cos(n.args[0]) if isinstance(n, sp.sin) else sp.sin(n.args[0]))


def _iv_usub(g, k, deps, x):
    """g = k * f(u) * c*u' style product: antiderivative and the 'forgot the substitution' slips."""
    t = sp.Dummy("t")
    for i, f in enumerate(deps):
        rest = k * _prod([d for j, d in enumerate(deps) if j != i])
        if isinstance(f, sp.Function) and len(f.args) == 1:
            u, outer = f.args[0], type(f)(t)
        elif isinstance(f, sp.Pow) and not f.exp.has(x) and f.exp != -1 and f.base.has(x):
            u, outer = f.base, t ** f.exp
        else:
            continue
        du = sp.diff(u, x)
        if du == 0 or _linear(u, x) is not None:
            continue
        ratio = sp.cancel(rest / du)
        if ratio.has(x):
            continue
        try:
            H = sp.integrate(outer, t)
        except Exception:
            continue
        if H.has(sp.Integral):
            return None
        Hu = H.subs(t, u)
        swapped = _swap_trig(Hu) if Hu.has(sp.sin) or Hu.has(sp.cos) else None
        extra = [(ratio * swapped, _m("integration_error", "swap", g))] if swapped is not None and swapped != Hu else []
        return ratio * Hu, extra + [(rest * Hu, _m("integration_error", "usub", g)),
                            (Hu, _m("integration_error", "usub", g)),
                            (outer.subs(t, u) * rest * x, _m("integration_error", "usub", g))]
    return None


def iv(g: sp.Basic, x: sp.Symbol) -> Optional[Tuple[sp.Basic, VarList]]:
    """Antiderivative (no constant) of g plus single-slip variants, or None if unsupported."""
    if not g.has(x):
        return g * x, [(g, _m("integration_error", "const", g))]
    if isinstance(g, sp.Add):
        parts = [iv(a, x) for a in g.args]
        if any(p is None for p in parts):
            return None
        vs: VarList = []
        per_term: list = []
        for i, (c, sub) in enumerate(parts):
            rest = sp.Add(*[p[0] for j, p in enumerate(parts) if j != i])
            vs.append((rest, _m("dropped_term", "int-dropped", g.args[i])))
            if g.args[i].has(x):
                vs.append((rest + g.args[i], _m("integration_error", "unintegrated", g.args[i])))
            per_term.append(list(sub))
            for e, m in sub:
                vs.append((rest + e, m))
        vs.extend(_combo_variants(parts, per_term))
        return sp.Add(*[p[0] for p in parts]), vs
    if isinstance(g, sp.Mul):
        consts = [a for a in g.args if not a.has(x)]
        deps = [a for a in g.args if a.has(x)]
        k = _prod(consts)
        if len(deps) != 1:
            return _iv_usub(g, k, deps, x)
        r = iv(deps[0], x)
        if r is None:
            return None
        c, sub = r
        vs = []
        for e, m in sub:
            m2 = dict(m)
            if m.get("focus") == deps[0] and k != 1:
                m2["focus"] = g
            vs.append((k * e, m2))
        if k != 1:
            vs.append((c, _m("integration_error", None, g)))
            vs.append((k * k * c, _m("integration_error", None, g)))
        return k * c, vs
    if g == x or isinstance(g, sp.Pow):
        b, n = (x, sp.Integer(1)) if g == x else g.args
        if n.has(x):
            if not b.has(x) and b != sp.E:
                u = n
                a = _linear(u, x)
                if a is not None:
                    return g / (a * sp.log(b)), [(g / sp.log(b), _m("integration_error", "chain", g)),
                                                 (g / a, _m("integration_error", None, g))]
            return None
        a = _linear(b, x)
        if a is None:
            return None
        if n == -1:
            vs = [(sp.log(b), _m("integration_error", "chain", g))] if a != 1 else []
            vs.append((-1 / b ** 2 / a, _m("integration_error", None, g)))
            return sp.log(b) / a, vs
        F = b ** (n + 1) / ((n + 1) * a)
        vs = [(b ** (n + 1) / (n + 1) * (1 if a == 1 else 1), _m("integration_error", "chain", g))] if a != 1 else []
        vs += [(b ** (n + 1) / a, _m("integration_error", None, g)),
               (b ** (n + 1) / (n * a), _m("integration_error", None, g)),
               (n * b ** (n - 1) / a, _m("integration_error", None, g)),
               (b ** n / ((n + 1) * a), _m("integration_error", None, g)),
               (b ** n / a, _m("integration_error", None, g))]
        return F, vs
    if isinstance(g, (sp.sin, sp.cos, sp.exp)):
        u = g.args[0]
        a = _linear(u, x)
        if a is None:
            return None
        if isinstance(g, sp.sin):
            F = -sp.cos(u) / a
            wrong = [(sp.cos(u) / a, None), (-sp.cos(u), "chain"), (-a * sp.cos(u), None), (-sp.sin(u) / a, "swap")]
        elif isinstance(g, sp.cos):
            F = sp.sin(u) / a
            wrong = [(-sp.sin(u) / a, None), (sp.sin(u), "chain"), (a * sp.sin(u), None), (sp.cos(u) / a, "swap")]
        else:
            F = sp.exp(u) / a
            wrong = [(sp.exp(u), "chain"), (a * sp.exp(u), None), (u * sp.exp(u) / a, None)]
        vs = []
        for w, site in wrong:
            if site == "chain" and a == 1:
                continue
            vs.append((w, _m("integration_error", site, g)))
        return F, vs
    return None


# --------------------------------------------------------------------------
# Matching helpers
# --------------------------------------------------------------------------

def _match_variants(variants: VarList, sampler: nm.Sampler, vb, up_to_const=False, skip=None, limit=160):
    seen = set()
    n = 0
    for e, m in variants:
        if e in seen:
            continue
        seen.add(e)
        n += 1
        if n > limit:
            break
        ve = sampler.val(e)
        if ve is None:
            continue
        if up_to_const:
            if nm.vec_const(nm.vec_sub(vb, ve)) is not None:
                return e, m
        elif nm.vec_close(vb, ve):
            return e, m
    return None


def _diag_from_meta(m: Meta, conf=0.85) -> Diag:
    typ, site = m["type"], m["site"]
    wrong = m.get("wrong")
    if typ == "power_rule_error" and wrong is not None:
        site = "wrote"
    d = make(typ, conf, m["focus"], site=site, wrong=wrong, outer=m.get("outer"))
    d.site = m["site"]
    d.ctx["meta"] = {"site": m["site"]}
    return d


def rule_diagnosis(ptype: str, expr: sp.Basic, bad: sp.Basic, x: sp.Symbol) -> Optional[Diag]:
    """Error-injection diagnosis for derivative / integral problems."""
    s = nm.Sampler(x.name, positive=nm.needs_positive(expr) or nm.needs_positive(bad))
    if ptype == "derivative":
        correct, vs = dv(expr, x)
        vb = s.val(nm.safe_doit(bad))
        if vb is None:
            return None
        hit = _match_variants(vs, s, vb)
        if hit:
            return _diag_from_meta(hit[1])
        return None
    if ptype == "integral":
        r = iv(expr, x)
        if r is None:
            return None
        correct, vs = r
        b0 = bad.subs(sp.Symbol("C"), 0)
        vb = s.val(b0)
        if vb is None:
            return None
        hit = _match_variants(vs, s, vb, up_to_const=True)
        if hit:
            return _diag_from_meta(hit[1])
    return None


# --------------------------------------------------------------------------
# Algebra hypotheses (previous valid line R -> bad line B)
# --------------------------------------------------------------------------

def _terms(raw: sp.Basic, ev: sp.Basic) -> List[sp.Basic]:
    seen, out = set(), []
    cand = flat_add(raw) if isinstance(raw, sp.Add) else []
    try:
        if cand:
            exp_parts = []
            for t in cand:
                exp_parts.extend(sp.Add.make_args(sp.expand(t)))
            cand = cand + exp_parts
        cand = cand + list(sp.Add.make_args(sp.expand(ev)))
    except Exception:
        pass
    for t in cand:
        if t not in seen and not t.is_zero:
            seen.add(t)
            out.append(t)
    return out[:14]


def _neg(vec):
    return nm.vec_scale(vec, -1.0)



def _expansion_slips(n, fac):
    """Products of sums multiplied out with one product missing (dropped term) or only first and last (FOIL)."""
    out = []
    sums = [f for f in fac if isinstance(f, sp.Add) and 2 <= len(f.args) <= 4]
    pows = [f for f in fac if isinstance(f, sp.Pow) and isinstance(f.base, sp.Add) and f.exp == 2 and len(f.base.args) == 2]
    if not sums and not pows:
        return out
    facs = []
    for f in fac:
        if isinstance(f, sp.Pow) and isinstance(f.base, sp.Add) and f.exp == 2 and len(f.base.args) == 2:
            facs.extend([f.base, f.base])
        else:
            facs.append(f)
    if sum(1 for f in facs if isinstance(f, sp.Add)) < 1 or len(facs) < 2:
        return out
    parts = [flat_add(f) if isinstance(f, sp.Add) else [f] for f in facs]
    size = 1
    for p in parts:
        size *= len(p)
    if size > 24 or size < 3:
        return out
    prods = [sp.Mul(*combo) for combo in __import__("itertools").product(*parts)]
    adds = [p for p in parts if len(p) > 1]
    if len(adds) == 2 and len(adds[0]) == 2 and len(adds[1]) == 2 and len(facs) == 2:
        out.append(("distribution_error", None, n, n, sp.Add(prods[0], prods[3])))
    for i, p in enumerate(prods):
        out.append(("dropped_term", None, p, n, sp.Add(*[q for j, q in enumerate(prods) if j != i])))
    return out


def _exp_of(f):
    if isinstance(f, sp.Symbol):
        return f, sp.Integer(1)
    if isinstance(f, sp.Pow) and f.exp.is_number:
        b, e = f.args
        if e == -1 and isinstance(b, sp.Pow) and b.exp.is_number:
            return b.base, -b.exp
        if e == -1 and isinstance(b, sp.Symbol):
            return b, sp.Integer(-1)
        if b.free_symbols:
            return b, e
    return None


def _exponent_quotient(n, fac):
    out = []
    items = [(i, _exp_of(f)) for i, f in enumerate(fac)]
    items = [(i, t) for i, t in items if t is not None]
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            (i, (b1, e1)), (j, (b2, e2)) = items[a], items[b]
            if b1 != b2 or e1 * e2 >= 0:
                continue
            m, k = (e1, -e2) if e1 > 0 else (e2, -e1)
            rest = [f for t, f in enumerate(fac) if t not in (i, j)]
            out.append(("exponent_rule_error", "div-ratio", n, n, _prod(rest) * b1 ** (m / k)))
    return out


def _partial_division(n, fac):
    out = []
    adds = [f for f in fac if isinstance(f, sp.Add) and 2 <= len(f.args) <= 4]
    dens = [f for f in fac if isinstance(f, sp.Pow) and f.exp == -1]
    if len(adds) != 1 or len(dens) != 1:
        return out
    a, dn = adds[0], dens[0]
    rest = [f for f in fac if f is not a and f is not dn]
    terms = flat_add(a)
    site_type = ("distribution_error", "div") if dn.base.is_number else ("fraction_error", "div-first")
    for i in range(len(terms)):
        wrong = sp.Add(*[(t * dn if j == i else t) for j, t in enumerate(terms)])
        out.append((site_type[0], site_type[1], n, n, _prod(rest) * wrong))
    return out


def _structural_candidates(raw: sp.Basic):
    """Yield (type, site, focus, wrong_node_replacement_expr) from the written form."""
    nodes = []
    stack = [raw]
    while stack:
        n = stack.pop()
        nodes.append(n)
        if isinstance(n, (sp.Add, sp.Mul, sp.Pow)):
            stack.extend(n.args)
    cands = []
    for n in nodes[:60]:
        if isinstance(n, sp.Mul):
            fac = flat_mul(n)
            adds = [f for f in fac if isinstance(f, sp.Add)]
            others = [f for f in fac if not isinstance(f, sp.Add)]
            # distribution: factor times a sum, distributed to one term only
            if len(adds) == 1 and others and not all(o.is_Number and o == 1 for o in others):
                a = adds[0]
                terms = flat_add(a)
                if 2 <= len(terms) <= 5:
                    o = _prod(others)
                    for i in range(len(terms)):
                        wrong = sp.Add(*[(o * t if j == i else t) for j, t in enumerate(terms)])
                        cands.append(("distribution_error", None, n, n, wrong))
            # same base powers multiplied: exponents multiplied instead of added
            bases: Dict[sp.Basic, list] = {}
            for f in fac:
                if isinstance(f, sp.Pow) and f.exp.is_number:
                    bases.setdefault(f.base, []).append(f.exp)
                elif isinstance(f, sp.Symbol):
                    bases.setdefault(f, []).append(sp.Integer(1))
            for b, exps in bases.items():
                if len(exps) >= 2:
                    rest = [f for f in fac if not ((isinstance(f, sp.Pow) and f.base == b) or f == b)]
                    prod_e = sp.Mul(*exps)
                    cands.append(("exponent_rule_error", None, sp.Mul(*[b ** e for e in exps], evaluate=False), n,
                                  _prod(rest) * b ** prod_e))
            # a(b+c)... expansion with one product missing, or FOIL with the cross terms skipped
            cands.extend(_expansion_slips(n, fac))
            # exponents of a quotient divided instead of subtracted: x^m / x^n -> x^(m/n)
            cands.extend(_exponent_quotient(n, fac))
            # (a + b)/c written as a/c + b
            cands.extend(_partial_division(n, fac))
            # dividing powers of the variable: exponent of the denominator ignored / added
            try:
                nu0, de0 = sp.fraction(n)
                if de0 != 1 and nu0.has(sp.Symbol) :
                    xs = [sy for sy in n.free_symbols][:1]
                    for sy in xs:
                        dex = de0.as_powers_dict().get(sy)
                        if dex is not None and dex.is_number and dex > 0:
                            keep = de0 / sy ** dex
                            cands.append(("exponent_rule_error", "div-drop", n, n, nu0 / keep))
                            cands.append(("exponent_rule_error", "div-add", n, n, nu0 * sy ** dex / keep))
            except Exception:
                pass
            # cancelling across a sum: (t1 + t2)/D
            try:
                nu, de = sp.fraction(n)
            except Exception:
                nu, de = n, sp.Integer(1)
            if isinstance(nu, sp.Add) and de != 1 and not isinstance(de, sp.Add):
                terms = flat_add(nu)
                for t in terms:
                    q = sp.cancel(t / de)
                    rest = nu - t
                    cands.append(("fraction_error", "cancel", n, n, rest))
                    cands.append(("fraction_error", "cancel", n, n, rest + q))
        if isinstance(n, sp.Pow):
            b, e = n.args
            if isinstance(b, sp.Add) and e.is_Integer and e > 1:
                cands.append(("distribution_error", "power", n, n, sp.Add(*[t ** e for t in flat_add(b)])))
            if isinstance(b, sp.Pow) and b.exp.is_number and e.is_number:
                cands.append(("exponent_rule_error", "power", n, n, b.base ** (b.exp + e)))
        if isinstance(n, sp.Add):
            terms = flat_add(n)
            # a/b + c/d -> (a+c)/(b+d)
            fr = []
            for i, t in enumerate(terms):
                nu, de = sp.fraction(t)
                if de != 1:
                    fr.append((i, nu, de))
            for p in range(len(fr)):
                for q in range(p + 1, len(fr)):
                    i, n1, d1 = fr[p]
                    j, n2, d2 = fr[q]
                    wrong_pair = (n1 + n2) / (d1 + d2)
                    rest = [t for k, t in enumerate(terms) if k not in (i, j)]
                    focus = sp.Add(terms[i], terms[j], evaluate=False)
                    cands.append(("fraction_error", "add", focus, n, sp.Add(*rest) + wrong_pair))
            # x^a + x^b -> x^(a+b)
            pw = {}
            for i, t in enumerate(terms):
                if isinstance(t, sp.Pow) and t.exp.is_number and t.base.free_symbols:
                    pw.setdefault(t.base, []).append((i, t.exp))
                elif isinstance(t, sp.Symbol):
                    pw.setdefault(t, []).append((i, sp.Integer(1)))
            for b, lst in pw.items():
                if len(lst) >= 2:
                    (i, e1), (j, e2) = lst[0], lst[1]
                    rest = [t for k, t in enumerate(terms) if k not in (i, j)]
                    cands.append(("exponent_rule_error", "add", sp.Add(terms[i], terms[j], evaluate=False), n,
                                  sp.Add(*rest) + b ** (e1 + e2)))
    combined: Dict[str, dict] = {}
    for typ, site, focus, node, wrong in cands:
        if site in ("div-drop", "div-add"):
            combined.setdefault(site, {})[node] = wrong
    for site, mapping in combined.items():
        if len(mapping) >= 2:
            cands.append(("exponent_rule_error", site, list(mapping)[0], None, mapping))
    return cands


def dropped_from_sum(pe: sp.Basic, bad: sp.Basic, x: sp.Symbol) -> Optional[Diag]:
    """bad equals the (evaluated) previous line with exactly one of its terms removed."""
    terms = list(sp.Add.make_args(pe))
    if len(terms) < 2 or len(terms) > 6:
        return None
    s = nm.Sampler(x.name, positive=nm.needs_positive(pe) or nm.needs_positive(bad))
    vp, vb = s.val(pe), s.val(bad)
    if vp is None or vb is None:
        return None
    d = nm.vec_sub(vb, vp)
    for t in terms:
        v = s.val(t)
        if v is not None and not nm.vec_is_zero(v) and nm.vec_close(d, _neg(v)):
            return make("dropped_term", 0.75, t)
    return None


def edit_diagnosis(bad_raw: sp.Basic, target: Optional[ed.Target], x: sp.Symbol, allow_drop: bool = True,
                   max_delta: float = 1e9) -> Optional[Diag]:
    """One local slip (number, sign, missing term) in the line as written."""
    if bad_raw is None or target is None or bad_raw.has(sp.Derivative) or bad_raw.has(sp.Integral):
        return None
    e = ed.best_edit(bad_raw, x, target, allow_drop, max_delta)
    if e is None:
        return None
    if e.kind == "sign":
        return make("sign_error", 0.75, e.focus, site="bracket" if e.whole else None)
    if e.kind == "num":
        return make("arithmetic_slip", 0.7, e.focus, site="num")
    return make("dropped_term", 0.7, e.new)


def _monomial_present(t: sp.Basic, terms: List[sp.Basic], x: sp.Symbol) -> bool:
    """The very same term is still written in the new line (so it was not dropped)."""
    if any(b == t for b in terms):
        return True
    try:
        s = nm.Sampler(x.name, positive=nm.needs_positive(t))
        vt = s.val(t)
        return any(nm.vec_close(s.val(b), vt) is True for b in terms)
    except Exception:
        return False


def algebra_diagnosis(raw: sp.Basic, ev: sp.Basic, bad: sp.Basic, x: sp.Symbol, bad_raw: Optional[sp.Basic] = None) -> Optional[Diag]:
    """Explain bad as one slip applied to the previous valid line (raw = written form, ev = value)."""
    s = nm.Sampler(x.name, positive=nm.needs_positive(ev) or nm.needs_positive(bad))
    vr, vb = s.val(ev), s.val(bad)
    if vr is None or vb is None:
        return None
    d = nm.vec_sub(vb, vr)
    if nm.vec_close(vb, _neg(vr)) and not nm.vec_is_zero(vr):
        return make("sign_error", 0.8, raw, site="whole")
    terms = _terms(raw, ev)
    tv = [(t, s.val(t)) for t in terms]
    for t, v in tv:
        if v is not None and nm.vec_close(d, nm.vec_scale(v, -2.0)) and not nm.vec_is_zero(v):
            return make("sign_error", 0.8, t)
    # structural rewrites of the written form
    try:
        for typ, site, focus, node, wrong in _structural_candidates(raw):
            cand = raw.xreplace(wrong if node is None else {node: wrong})
            vc = s.val(cand)
            if vc is not None and nm.vec_close(vb, vc):
                return make(typ, 0.8, focus, site=site)
    except Exception:
        pass
    bad_terms = flat_add(bad_raw) if bad_raw is not None else None
    for t, v in tv:
        if v is not None and nm.vec_close(d, _neg(v)) and not nm.vec_is_zero(v):
            if bad_terms is not None and _monomial_present(t, bad_terms, x):
                continue  # a term like it is still there: more likely a wrong number than a lost term
            return make("dropped_term", 0.75, t)
    # dropped factor
    if isinstance(ev, sp.Mul):
        for f in flat_mul(ev):
            if not f.has(x):
                continue
            vf = s.val(f)
            if vf is not None and not nm.vec_is_zero(vf):
                q = [None if (a is None or b is None or abs(b) < 1e-9) else a / b for a, b in zip(vr, vf)]
                if nm.vec_close(vb, q):
                    return make("dropped_term", 0.55, f, site="factor")
    if bad_raw is not None:
        de = edit_diagnosis(bad_raw, ed.value_target(x.name, ev, bad, x), x)
        if de is not None:
            return de
    c = nm.vec_const(d)
    if c is not None and abs(c) > 1e-9:
        consts = [t for t in terms if not t.has(x) and not t.free_symbols]
        return make("arithmetic_slip", 0.65, consts[0] if consts else raw, site="const")
    for t, v in tv:
        if v is not None and t.has(x):
            c = nm.vec_ratio_const(d, v)
            if c is not None and abs(c) > 1e-9:
                return make("arithmetic_slip", 0.6, t, site="coeff")
    k = nm.vec_ratio_const(vb, vr)
    if k is not None and abs(abs(k) - 1) > 1e-9 and abs(k) > 1e-9:
        return make("arithmetic_slip", 0.5, raw, site="scale")
    return two_slip_diagnosis(bad_raw, ed.value_target(x.name, ev, bad, x), x)


def two_slip_diagnosis(bad_raw, target, x) -> Optional[Diag]:
    """Two slips in one line: name the one a teacher would point at first, with low confidence."""
    if bad_raw is None or target is None or bad_raw.has(sp.Derivative) or bad_raw.has(sp.Integral):
        return None
    e = ed.best_two_edits(bad_raw, x, target)
    if e is None:
        return None
    if e.kind == "sign":
        return make("sign_error", 0.4, e.focus, site="bracket" if e.whole else None)
    return make("arithmetic_slip", 0.4, e.focus, site="num")


def factor_sign_diag(bad_raw: sp.Basic, target_ev: sp.Basic, x: sp.Symbol) -> Optional[Diag]:
    """Does flipping one sign inside one bracket of the written product give the target?"""
    s = nm.Sampler(x.name, positive=nm.needs_positive(target_ev))
    vt = s.val(target_ev)
    if vt is None or not isinstance(bad_raw, (sp.Mul, sp.Pow)):
        return None
    if isinstance(bad_raw, sp.Mul):
        facs = flat_mul(bad_raw)
        for i, f in enumerate(facs):
            if not (isinstance(f, sp.Add) and 2 <= len(f.args) <= 4):
                continue
            terms = flat_add(f)
            for t in terms:
                new = sp.Add(*[(-u if u == t else u) for u in terms])
                cand = sp.Mul(*[(new if j == i else g) for j, g in enumerate(facs)])
                vc = s.val(cand)
                if vc is not None and nm.vec_close(vc, vt):
                    return make("sign_error", 0.75, f, site="factor")
    nodes = [n for n in sp.preorder_traversal(bad_raw) if isinstance(n, sp.Add) and 2 <= len(n.args) <= 4][:6]
    for node in nodes:
        terms = flat_add(node)
        for t in terms:
            new = sp.Add(*[(-u if u == t else u) for u in terms])
            vc = s.val(bad_raw.xreplace({node: new}))
            if vc is not None and nm.vec_close(vc, vt):
                return make("sign_error", 0.75, node, site="factor")
    return None


def quad_diag(f0: sp.Basic, values: list, x: sp.Symbol) -> Optional[Diag]:
    """Roots listed by the student vs the polynomial they should come from: one sign or number off."""
    try:
        if not f0.is_polynomial(x) or any(v.has(sp.Float) for v in values):
            return None
        P = sp.Poly(f0, x)
        n = P.degree()
        if n < 1 or len(values) != n:
            return None
        g = sp.expand(P.LC() * sp.Mul(*[(x - v) for v in values]))
        diff = sp.expand(g - sp.expand(f0))
        if diff == 0:
            return None
        for t in sp.Add.make_args(sp.expand(f0)):
            if sp.expand(diff + 2 * t) == 0:
                return make("sign_error", 0.7, t, site="quad")
        if not diff.has(x):
            consts = [t for t in sp.Add.make_args(sp.expand(f0)) if not t.has(x)]
            return make("arithmetic_slip", 0.6, consts[0] if consts else diff, site="quad")
        for t in sp.Add.make_args(sp.expand(f0)):
            if t.has(x) and sp.simplify(diff / t).is_number:
                return make("arithmetic_slip", 0.55, t, site="quad")
    except Exception:
        return None
    return None


def unknown(ref_text: str) -> Diag:
    return make("unknown", 0.2, ref_text)
