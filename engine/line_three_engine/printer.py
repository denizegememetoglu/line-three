"""Print SymPy expressions in the notation students type (never Python **)."""
from __future__ import annotations

import sympy as sp

ADD, MUL, POW, ATOM = 1, 2, 3, 4

_NAMES = {sp.log: "ln", sp.Abs: "abs", sp.asin: "asin", sp.acos: "acos", sp.atan: "atan"}


def fmt(e) -> str:
    """Student-notation string for an expression, equation or Python number."""
    try:
        if isinstance(e, (int, float)):
            e = sp.sympify(e)
        if isinstance(e, sp.Equality):
            return f"{fmt(e.lhs)} = {fmt(e.rhs)}"
        return _p(e)[0]
    except Exception:
        return str(e).replace("**", "^").replace("*", " ")


def _wrap(t, need):
    s, p = t
    return f"({s})" if p < need else s


def _num(e):
    if isinstance(e, sp.Integer):
        return str(int(e)), (ATOM if e >= 0 else ADD)
    if isinstance(e, sp.Rational):
        s = f"{abs(e.p)}/{e.q}"
        return (s if e > 0 else "-" + s), (MUL if e > 0 else ADD)
    if isinstance(e, sp.Float):
        v = float(e)
        s = f"{v:.6g}"
        return s, (ATOM if v >= 0 else ADD)
    return str(e), ATOM


def _call(name, args):
    return f"{name}({', '.join(_p(a)[0] for a in args)})", ATOM


def _p(e):
    if e.is_Number:
        return _num(e)
    if isinstance(e, sp.Symbol):
        return e.name, ATOM
    if e is sp.pi:
        return "pi", ATOM
    if e is sp.E:
        return "e", ATOM
    if e is sp.I:
        return "i", ATOM
    if e is sp.oo:
        return "oo", ATOM
    if isinstance(e, sp.Derivative):
        return f"d/d{e.variables[0]}({_p(e.expr)[0]})", ATOM
    if isinstance(e, sp.Integral):
        return f"∫ ({_p(e.function)[0]}) d{e.variables[0]}", ATOM
    if isinstance(e, sp.exp):
        arg = e.args[0]
        s, p = _p(arg)
        if isinstance(arg, (sp.Symbol,)) or (arg.is_Integer and arg >= 0):
            return f"e^{s}", POW
        return f"e^({s})", POW
    if isinstance(e, sp.Add):
        terms = e.as_ordered_terms()
        out = ""
        for i, t in enumerate(terms):
            c, rest = t.as_coeff_Mul()
            neg = c.is_negative or (t.is_Number and t < 0)
            s = _p(-t)[0] if neg else _p(t)[0]
            if neg:
                tt = -t
                if isinstance(tt, sp.Add):
                    s = f"({s})"
                out += (" - " if i else "-") + s
            else:
                out += (" + " if i else "") + s
        return out, ADD
    if isinstance(e, sp.Mul):
        return _mul(e)
    if isinstance(e, sp.Pow):
        return _pow(e)
    if isinstance(e, sp.Function) or isinstance(e, sp.Abs):
        name = _NAMES.get(type(e), type(e).__name__)
        if isinstance(e, sp.log) and len(e.args) == 2:
            return f"log({_p(e.args[0])[0]}, {_p(e.args[1])[0]})", ATOM
        return _call(name, e.args)
    if isinstance(e, sp.Equality):
        return f"{fmt(e.lhs)} = {fmt(e.rhs)}", ADD
    return str(e).replace("**", "^").replace("*", " "), ATOM


def _pow(e):
    b, ex = e.base, e.exp
    if ex == sp.Rational(1, 2):
        return f"sqrt({_p(b)[0]})", ATOM
    if ex.is_negative:
        den = sp.Pow(b, -ex)
        ds, dp = _p(den) if den != 1 else ("1", ATOM)
        if dp < POW and not isinstance(den, sp.Pow):
            ds = f"({ds})"
        elif dp < POW:
            ds = f"({ds})"
        return f"1/{ds}", MUL
    bs, bp = _p(b)
    if bp < ATOM and not (isinstance(b, (sp.Function,)) and not isinstance(b, sp.exp)):
        bs = f"({bs})"
    if isinstance(b, sp.exp):
        bs = f"({bs})"
    xs, xp = _p(ex)
    if ex.is_Integer and ex >= 0 or isinstance(ex, sp.Symbol):
        return f"{bs}^{xs}", POW
    return f"{bs}^({xs})", POW


def _mul(e):
    coeff, rest = e.as_coeff_Mul()
    neg = coeff < 0 if coeff.is_Number else False
    coeff = abs(coeff) if coeff.is_Number else coeff
    num, den = [], []
    for f in rest.as_ordered_factors():
        if isinstance(f, sp.Pow) and f.exp.is_negative:
            den.append(sp.Pow(f.base, -f.exp))
        else:
            num.append(f)
    cn, cd = (coeff.p, coeff.q) if isinstance(coeff, sp.Rational) else (None, None)
    nstr = _join_product(num, cn if cn is not None and cn != 1 else None, coeff if cn is None and coeff != 1 else None)
    if cd is not None and cd != 1:
        den.insert(0, sp.Integer(cd))
    if not num and (cn is None or cn == 1) and coeff == 1:
        nstr = "1"
    if den:
        dstr = _join_product(den, None, None)
        if len(den) > 1:
            dstr = f"({dstr})"
        s = f"{nstr}/{dstr}"
        return ("-" + s if neg else s), (ADD if neg else MUL)
    return ("-" + nstr if neg else nstr), (ADD if neg else MUL)


def _join_product(factors, int_coeff, sym_coeff):
    items = []
    if int_coeff is not None:
        items.append((str(int(int_coeff)), "num"))
    elif sym_coeff is not None:
        items.append((_wrap(_p(sym_coeff), MUL + 1), "other"))
    for f in factors:
        s, p = _p(f)
        if isinstance(f, sp.Add) or p < POW and not isinstance(f, (sp.Mul,)):
            s = f"({s})"
            kind = "paren"
        elif isinstance(f, sp.Mul):
            s = f"({s})"
            kind = "paren"
        elif isinstance(f, sp.Pow) and f.exp.is_negative:
            s = f"({s})"
            kind = "paren"
        elif isinstance(f, sp.Symbol) or (isinstance(f, sp.Pow) and isinstance(f.base, sp.Symbol)):
            kind = "sym"
        elif f.is_Number or f in (sp.pi, sp.E):
            kind = "num" if f.is_Number else "sym"
        else:
            kind = "func"
        items.append((s, kind))
    out = ""
    prev = None
    for s, kind in items:
        if prev is None:
            out = s
        elif prev == "num" and kind in ("sym", "paren"):
            out += s
        elif prev in ("sym", "paren") and kind == "paren":
            out += s
        else:
            out += " " + s
        prev = kind
    return out or "1"
