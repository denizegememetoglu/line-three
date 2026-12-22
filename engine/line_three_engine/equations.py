"""Equation lines: parsing solution lists and comparing real solution sets."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import sympy as sp

from . import numeric as nm
from .diagnose import Diag, algebra_diagnosis, factor_sign_diag, make, quad_diag
from .forms import flat_add
from .parse import ParseError, normalize, parse_equation, parse_math, to_latex
from .printer import fmt

_NO_SOLUTION = {"no solution", "no solutions", "no real solution", "no real solutions", "none",
                "empty set", "no sol", "dne", "{}", "∅", "no roots", "no real roots"}


@dataclass
class SolLine:
    kind: str                       # "list" | "empty" | "eq" | "union"
    values: List[sp.Expr] = field(default_factory=list)
    eq: Optional[sp.Eq] = None      # evaluated equation (kind == "eq")
    raw_eq: Optional[sp.Eq] = None  # written form
    decimal: bool = False
    latex: str = ""
    raw_values: List[sp.Expr] = field(default_factory=list)


def _split_top(s: str) -> List[str]:
    parts, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch in ",;" and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    out = []
    for p in parts:
        out.extend(re.split(r"\s+(?:or|and)\s+|\s*∨\s*", p, flags=re.I))
    return [p.strip() for p in out if p.strip()]


def _expand_pm(s: str) -> List[str]:
    s = s.replace("±", "+-")
    i = s.find("+-")
    if i < 0:
        return [s]
    out = []
    for sign in ("+", "-"):
        out.extend(_expand_pm(s[:i] + sign + s[i + 2:]))
    return out


def _has_var(var: str, text: str) -> bool:
    """True if the variable occurs in text, also glued to digits (2x) but not inside a word (exp)."""
    return re.search(r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(var), text) is not None


_SET_PREFIX = re.compile(r"^\s*(?:(?:the\s+)?solution\s+set(?:\s+is)?|solutions?(?:\s+are)?|s)\s*[:=]?\s*(?=\{)", re.I)


def set_notation(text: str, var: str = "x") -> str:
    """Rewrite a solution written as a set, ``{2, -2}``, ``x ∈ {2, -2}`` or ``S = {2, -2}``,
    as ``x = 2, -2``. Anything else comes back unchanged.

    Only for student lines and the line preview: the spoiler guard reads model replies its own way."""
    s = _SET_PREFIX.sub("", str(text).strip(), count=1)
    m = re.fullmatch(r"(?:%s\s*(?:∈|\\in|in)\s*)?\{(.*)\}" % re.escape(var), s, flags=re.S)
    if not m:
        return text
    inner = m.group(1).strip()
    if not inner:
        return "no solution"
    return inner if "=" in inner else f"{var} = {inner}"


def parse_solve_line(text: str, var: str = "x") -> SolLine:
    s = normalize(text)
    s = s.replace("{", "").replace("}", "")
    low = s.strip().lower().rstrip(".")
    if low in _NO_SOLUTION or re.fullmatch(r"(x|%s)\s*(∈|in)\s*(∅|empty set)" % re.escape(var), low):
        return SolLine("empty", [], latex=r"\text{no solution}")
    pieces = _split_top(s)
    if not pieces:
        raise ParseError("This line is empty. Write an equation or a solution, for example x = 2 or x = -3.")
    values: List[sp.Expr] = []
    raws: List[sp.Expr] = []
    decimal = False
    list_like = True
    for p in pieces:
        if p.count("=") > 1:
            raise ParseError("An equation needs exactly one equals sign, for example 2x + 1 = 7.")
        if "=" in p:
            lhs, rhs = [t.strip() for t in p.split("=")]
            if lhs == var and not _has_var(var, rhs):
                src = rhs
            elif rhs == var and not _has_var(var, lhs):
                src = lhs
            else:
                list_like = False
                break
        else:
            if not values:
                raise ParseError("Write the answer as an equation, for example x = 2.")
            src = p
        for variant in _expand_pm(src):
            if "." in variant:
                decimal = True
            values.append(parse_math(variant, var))
            try:
                raws.append(parse_math(variant, var, evaluate=False))
            except ParseError:
                raws.append(values[-1])
    if list_like and values:
        # remove duplicates (e.g. x = 3 or x = 3)
        uniq: List[sp.Expr] = []
        for v in values:
            if not any(nm.equal(v, u, var) for u in uniq):
                uniq.append(v)
        lx = r" \text{ or } ".join(f"{var} = {to_latex(v)}" for v in uniq)
        return SolLine("list", uniq, decimal=decimal, latex=lx, raw_values=raws)
    if len(pieces) != 1:
        # several equations joined by "or" (zero-product step): the solution set is the union
        xs = sp.Symbol(var)
        uvals: List[sp.Expr] = []
        raws = []
        for p in pieces:
            e = parse_equation(p, var)
            sset = solve_real(e.lhs - e.rhs, xs)
            if sset.kind != "finite":
                raise ParseError("I could not read this as solutions. Try x = 2 or x = -3.")
            uvals.extend(sset.values)
            raws.append(to_latex(e))
        return SolLine("union", uvals, latex=r" \text{ or } ".join(raws))
    ev = parse_equation(pieces[0], var)
    try:
        raw = parse_equation(pieces[0], var, evaluate=False)
    except Exception:
        raw = ev
    return SolLine("eq", eq=ev, raw_eq=raw, latex=to_latex(raw))


# ---------------------------------------------------------------------------
# Solution sets
# ---------------------------------------------------------------------------

@dataclass
class SolSet:
    kind: str                       # "finite" | "all" | "other" | "unknown"
    values: List[sp.Expr] = field(default_factory=list)


_SET_CACHE: dict = {}


def _solvable(f: sp.Basic, x: sp.Symbol) -> bool:
    if sp.count_ops(f) > 90:
        return False
    if f.has(sp.Derivative) or f.has(sp.Integral):
        return False
    funcs = [a for a in f.atoms(sp.Function) if a.has(x)]
    if funcs:
        # transcendental parts must not be mixed with polynomial parts of x
        dummies = {a: sp.Dummy() for a in funcs}
        rest = f.xreplace(dummies)
        if rest.has(x):
            return False
        for a in funcs:
            for arg in a.args:
                if not (arg.is_polynomial(x) and sp.degree(arg, x) <= 1):
                    return False
    return True


def solve_real(f: sp.Basic, x: sp.Symbol) -> SolSet:
    """Real solutions of f(x) = 0 (poles excluded by solveset)."""
    key = (f, x)
    if key in _SET_CACHE:
        return _SET_CACHE[key]
    res = SolSet("unknown")
    try:
        if not f.has(x):
            res = SolSet("all") if sp.simplify(f) == 0 else SolSet("finite", [])
        elif _solvable(f, x):
            S = sp.solveset(f, x, domain=sp.S.Reals)
            if S == sp.S.Reals:
                res = SolSet("all")
            elif isinstance(S, sp.FiniteSet):
                vals = [v for v in S if v.is_real is not False]
                res = SolSet("finite", vals)
            elif S == sp.S.EmptySet:
                res = SolSet("finite", [])
            elif isinstance(S, sp.ConditionSet):
                res = SolSet("unknown")
            else:
                res = SolSet("other")
    except Exception:
        res = SolSet("unknown")
    if len(_SET_CACHE) > 200:
        _SET_CACHE.clear()
    _SET_CACHE[key] = res
    return res


def _num(v):
    try:
        c = complex(sp.N(v, 20))
        return c.real if abs(c.imag) < 1e-12 else None
    except Exception:
        return None


def compare_sets(a: List[sp.Expr], b: List[sp.Expr], decimal_b: bool = False) -> Tuple[List[sp.Expr], List[sp.Expr]]:
    """Return (in a not in b, in b not in a)."""
    tol = 5e-3 if decimal_b else 1e-8

    def close(u, v):
        nu, nv = _num(u), _num(v)
        if nu is None or nv is None:
            return False
        return abs(nu - nv) <= tol * (1 + abs(nu))

    only_a = [u for u in a if not any(close(u, v) for v in b)]
    only_b = [v for v in b if not any(close(u, v) for u in a)]
    return only_a, only_b


# ---------------------------------------------------------------------------
# Checking one line
# ---------------------------------------------------------------------------

def eq_to_f(eq: sp.Eq) -> sp.Basic:
    return eq.lhs - eq.rhs


def line_eq(line: SolLine, x: sp.Symbol):
    """Equation form of a line (a single value x = v becomes Eq(x, v))."""
    if line.kind == "eq":
        return line.eq, line.raw_eq
    if line.kind == "list" and len(line.values) == 1:
        e = sp.Eq(x, line.values[0], evaluate=False)
        return e, e
    return None, None


def _one_sided(prev_ev: sp.Eq, v, x: sp.Symbol) -> bool:
    """``a x = k`` became ``x = k``: the left side was divided but the right side kept as it was."""
    for A, B in ((prev_ev.lhs, prev_ev.rhs), (prev_ev.rhs, prev_ev.lhs)):
        if A.has(x) and not B.has(x) and A != x and nm.equal(B, v, x.name) and sp.Poly(sp.together(A), x).degree() == 1 if A.is_polynomial(x) else False:
            return True
    return False


def _value_structural(prev_raws: List[sp.Expr], line: SolLine) -> Optional[Diag]:
    """A listed value is an earlier written value with one structural slip (for example (a + b)/c as a/c + b)."""
    from .diagnose import _structural_candidates
    for pr in prev_raws:
        try:
            for typ, site, focus, node, wrong in _structural_candidates(pr):
                if node is None:
                    continue
                cand = pr.xreplace({node: wrong})
                if nm.equal(cand, pr, "x"):
                    continue
                if any(nm.equal(cand, v, "x") for v in line.values):
                    return make(typ, 0.7, focus, site=site)
        except Exception:
            continue
    return None


def _repeated_value(line: SolLine):
    vals = line.raw_values or []
    for i, a in enumerate(vals):
        for b in vals[i + 1:]:
            if nm.equal(a, b, "x"):
                return line.values[0] if not line.values else _first_matching(line.values, a)
    return None


def _first_matching(values, a):
    for v in values:
        if nm.equal(v, a, "x"):
            return v
    return a


def _value_slip(true_v, wrote_v) -> Diag:
    """One listed value differs from the one the equation gives: a sign flip or a wrong number."""
    if nm.equal(-true_v, wrote_v, "x"):
        return make("sign_error", 0.7, fmt(wrote_v), site="value")
    return make("arithmetic_slip", 0.65, fmt(wrote_v), site="value")


def _unbalanced_or_slip(prev_raw, prev_ev, line, x) -> Optional[Diag]:
    """An equation line that lost roots: one-sided changes and local slips are not 'lost solutions'."""
    Lp, Rp, Ln, Rn = prev_ev.lhs, prev_ev.rhs, line.eq.lhs, line.eq.rhs
    try:
        same_r, same_l = nm.equal(Rp, Rn, x.name), nm.equal(Lp, Ln, x.name)
    except Exception:
        return None
    if same_r and same_l:
        return None
    d = _refine(prev_raw, prev_ev, line.eq, x, line.raw_eq)
    if d is None:
        return None
    if d.type in ("sign_error", "arithmetic_slip", "distribution_error", "exponent_rule_error", "fraction_error"):
        return d
    if same_r != same_l and d.type == "invalid_equation_step":
        A, B = (Lp, Ln) if same_r else (Rp, Rn)
        try:
            diff = sp.expand(A - B)
            if len(sp.Add.make_args(diff)) == 1 and diff != 0:
                return d
        except Exception:
            return None
        if _natural_scaling(A, B, x, nm.Sampler(x.name, positive=nm.needs_positive(A) or nm.needs_positive(B))):
            return d
    return None


def _natural_scaling(A, B, x, smp) -> bool:
    """B is A divided or multiplied by a whole number (3x^2 -> x^2): one side was scaled alone."""
    try:
        c = nm.vec_ratio_const(smp.val(B), smp.val(A))
    except Exception:
        return False
    if c is None or abs(c) < 1e-9 or abs(abs(c) - 1) < 1e-9:
        return False
    for v in (abs(c), 1.0 / abs(c)):
        if v >= 2 - 1e-9 and abs(v - round(v)) < 1e-9:
            return True
    return False


def _root_edit(prev_ev: sp.Eq, new_raw: sp.Eq, x: sp.Symbol) -> Optional[Diag]:
    """One number or sign of the new equation changed so that every earlier root is kept."""
    from . import edits as ed
    from .diagnose import edit_diagnosis
    pset = solve_real(prev_ev.lhs - prev_ev.rhs, x)
    if pset.kind != "finite" or not pset.values:
        return None
    tgt = ed.root_target(pset.values)
    if tgt is None:
        return None
    f = sp.Add(new_raw.lhs, sp.Mul(-1, new_raw.rhs, evaluate=False), evaluate=False)
    d = edit_diagnosis(f, tgt, x, allow_drop=False, max_delta=2)
    return d


def _refine(prev_raw: sp.Eq, prev_ev: sp.Eq, new_ev: sp.Eq, x: sp.Symbol, new_raw: Optional[sp.Eq] = None) -> Optional[Diag]:
    """Look for a single algebra slip between two consecutive equations."""
    Lp, Rp = prev_ev.lhs, prev_ev.rhs
    Ln, Rn = new_ev.lhs, new_ev.rhs
    try:
        smp = nm.Sampler(x.name, positive=nm.needs_positive(Lp) or nm.needs_positive(Ln))
        same_r = nm.equal(Rp, Rn, x.name)
        same_l = nm.equal(Lp, Ln, x.name)
        if same_r != same_l:
            # exactly one side changed: look for a slip on that side, else a one-sided operation
            A, B, raw_side = (Lp, Ln, prev_raw.lhs) if same_r else (Rp, Rn, prev_raw.rhs)
            nb = None if new_raw is None else (new_raw.lhs if same_r else new_raw.rhs)
            d = algebra_diagnosis(raw_side, A, B, x, bad_raw=nb)
            if _natural_scaling(A, B, x, smp) and (d is None or d.type in ("arithmetic_slip", "dropped_term")):
                return make("invalid_equation_step", 0.65, fmt(prev_ev), site="oneside")
            if d is not None and d.type in ("sign_error", "distribution_error", "exponent_rule_error",
                                            "fraction_error", "arithmetic_slip") and d.site != "scale":
                return d
            return make("invalid_equation_step", 0.7, fmt(prev_ev), site="oneside")
        if not same_r and not same_l:
            vR, vRn = smp.val(Rp), smp.val(Rn)
            vL, vLn = smp.val(Lp), smp.val(Ln)
            if None not in (vR, vRn, vL, vLn):
                c = nm.vec_ratio_const(vRn, vR)
                if c is not None and abs(c - 1) > 1e-9 and abs(c) > 1e-9 and not Rp.has(x) and \
                        not nm.vec_close(vLn, nm.vec_scale(vL, c)) and \
                        nm.equal(sp.diff(Ln, x), c * sp.diff(Lp, x), x.name) is True and len(sp.Add.make_args(sp.expand(Lp))) >= 2:
                    # one side scaled by c, but not every term of the other side was
                    return make("invalid_equation_step", 0.6, fmt(prev_ev))
        if same_r:
            d = algebra_diagnosis(prev_raw.lhs, Lp, Ln, x)
            if d:
                return d
        if nm.equal(Lp, Ln, x.name):
            d = algebra_diagnosis(prev_raw.rhs, Rp, Rn, x)
            if d:
                return d
        fp_ev = Lp - Rp
        fp_raw = sp.Add(prev_raw.lhs, sp.Mul(-1, prev_raw.rhs, evaluate=False), evaluate=False)
        fn = Ln - Rn
        scales = [sp.Integer(1), sp.Integer(-1)]
        try:
            if fp_ev.is_polynomial(x) and fn.is_polynomial(x):
                pp, pn = sp.Poly(fp_ev, x), sp.Poly(fn, x)
                if pp.degree() == pn.degree() and pn.LC() != 0:
                    c = sp.nsimplify(pp.LC() / pn.LC())
                    if c not in scales:
                        scales.append(c)
        except Exception:
            pass
        for c in scales:
            d = algebra_diagnosis(fp_raw, fp_ev, c * fn, x)
            if d:
                return d
        if new_raw is not None:
            d = _root_edit(prev_ev, new_raw, x)
            if d is not None:
                return d
    except Exception:
        return None
    return None


def check_line(orig_eq: sp.Eq, orig_set: SolSet, line: SolLine, prev_raw: sp.Eq, prev_ev: sp.Eq,
               x: sp.Symbol, is_last: bool = True,
               prev_vals_raw: Optional[List[sp.Expr]] = None) -> Tuple[str, str, Optional[Diag], Optional[dict]]:
    """Returns (status, detail, diag, note); status is 'valid', 'invalid' or 'unverified'."""
    f0 = eq_to_f(orig_eq)
    if line.kind == "eq":
        fl = eq_to_f(line.eq)
        s = nm.Sampler(x.name, positive=nm.needs_positive(fl) or nm.needs_positive(f0))
        v0, vl = s.val(f0), s.val(fl)
        if v0 is not None and vl is not None:
            c = nm.vec_ratio_const(vl, v0)
            if c is not None and abs(c) > 1e-9:
                return "valid", "", None, None
        new_set = solve_real(fl, x)
        vals = new_set.values
        decimal = False
    elif line.kind == "empty":
        new_set = SolSet("finite", [])
        vals, decimal = [], False
    elif line.kind == "union":
        new_set = SolSet("finite", list(line.values))
        vals, decimal = list(line.values), False
    else:
        new_set = SolSet("finite", list(line.values))
        vals, decimal = list(line.values), line.decimal

    if orig_set.kind == "finite" and new_set.kind == "finite":
        lost, gained = compare_sets(orig_set.values, vals, decimal)
        if not lost and not gained:
            return "valid", "", None, None
        is_list = line.kind in ("list", "empty")
        if line.kind == "eq" and prev_ev is not None and line.eq.rhs == 0 and prev_ev.rhs == 0:
            fd = factor_sign_diag(line.raw_eq.lhs, prev_ev.lhs, x)
            if fd is not None:
                return "invalid", "This line does not have the same solutions as the equation before it.", fd, None
        if lost and not gained and is_list and len(lost) == 1:
            dup = _repeated_value(line)
            if dup is not None:
                return "invalid", "A value is repeated and another one is missing.", _value_slip(lost[0], dup), None
        if lost and not gained and line.kind == "eq" and prev_ev is not None:
            nd = _unbalanced_or_slip(prev_raw, prev_ev, line, x)
            if nd is not None:
                return "invalid", "This line does not have the same solutions as the equation before it.", nd, None
        if lost and not gained:
            focus = prev_ev if prev_ev is not None else orig_eq
            d = make("lost_solution", 0.75, fmt(focus), site="eq" if line.kind == "eq" else "list")
            return "invalid", "This line has fewer solutions than the equation before it.", d, None
        if gained and not lost:
            if is_list and not is_last and prev_ev is not None:
                # candidate roots of the previous equation that the student will check next
                pset = solve_real(eq_to_f(prev_ev), x)
                if pset.kind == "finite" and not compare_sets(gained, pset.values, decimal)[0]:
                    note = {"type": "check_roots", "text": "Check each candidate root in the original equation; "
                                                            "some may not be solutions."}
                    return "valid", "", None, note
            if is_list:
                d = make("extraneous_solution", 0.75, fmt(gained[0]))
                return "invalid", "This line lists a value that is not a solution of the original equation.", d, None
            note = {"type": "check_roots", "text": "Squaring or multiplying by an expression can add extra roots: "
                                                    "check every root in the original equation at the end."}
            return "valid", "", None, note
        # changed in both directions
        d = None
        if is_list and prev_ev is not None and len(vals) == 1 and _one_sided(prev_ev, vals[0], x):
            return "invalid", "One side was changed without the other.", \
                make("invalid_equation_step", 0.65, fmt(prev_ev), site="oneside"), None
        if is_list and prev_vals_raw and line.values:
            vd = _value_structural(prev_vals_raw, line)
            if vd is not None:
                return "invalid", "One of the values on this line was rewritten wrongly.", vd, None
        if is_list and len(lost) == 1 and len(gained) == 1:
            return "invalid", "One of the values on this line is off.", _value_slip(lost[0], gained[0]), None
        if line.kind == "list" and len(line.values) >= 2 and prev_ev is not None:
            qd = quad_diag(eq_to_f(prev_ev), list(line.values), x)
            if qd is not None:
                return "invalid", "The values on this line do not come from the equation before it.", qd, None
        if lost and gained and len(lost) == len(gained):
            neg, _ = compare_sets([-v for v in lost], gained, decimal)
            if not neg:
                return "invalid", "The values on this line have the wrong signs.", \
                    make("sign_error", 0.75, fmt(prev_ev if prev_ev is not None else orig_eq), site="roots"), None
        new_eq, _ = line_eq(line, x)
        if new_eq is not None and prev_ev is not None:
            d = _refine(prev_raw, prev_ev, new_eq, x, _)
        if d is None:
            d = make("invalid_equation_step", 0.6, fmt(prev_ev if prev_ev is not None else orig_eq))
        return "invalid", "This line does not have the same solutions as the equation before it.", d, None

    if orig_set.kind == "all" and new_set.kind == "all":
        return "valid", "", None, None
    if orig_set.kind == "other" and new_set.kind == "other":
        try:
            if orig_set == new_set:
                return "valid", "", None, None
        except Exception:
            pass
    return "unverified", "", None, {"type": "unverified", "text": "I could not fully verify this line automatically."}


def isolated(line: SolLine) -> bool:
    return line.kind in ("list", "empty")
