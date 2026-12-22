"""Seeded-error benchmark generator.

For every reference solution in data/problems.json and every applicable
mutation operator, mutate line k (for every k where the operator applies).
The wrong line is verified with SymPy to differ from the reference line,
then the solution either continues consistently from the wrong line or is
truncated at the mistake (chosen by the seeded RNG). Unmutated reference
solutions become "correct" cases; prefixes whose last line is valid but
unfinished become "incomplete" cases.

Run: eval/.venv/bin/python eval/generate.py [--seed N] [--cap N]
Writes eval/cases.jsonl and prints counts per type.
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
from collections import Counter, defaultdict

from mlib import (ROOT, C, X, eq_to_student, is_finished, line_pieces, lines_equivalent, piece_eq, pm,
                  rebuild, sets_equal, sets_subset, solution_set, target_of, tidy, to_student)
import sympy as sp

SEED = 20261212
CAP_PER_TYPE = 80
BANK = ROOT / "data" / "problems.json"
OUT = ROOT / "eval" / "cases.jsonl"


# ------------------------------------------------------------ tree helpers
def sites(e, fn, skip_exp=False, skip_den=False):
    """All single-site rewrites of tree e. fn(node) -> list of (newnode, type, op)."""
    out = list(fn(e))
    if e.args and not e.is_Atom:
        for i, a in enumerate(e.args):
            if skip_exp and isinstance(e, sp.Pow) and i == 1:
                continue
            if skip_den and isinstance(e, sp.Pow) and i == 0 and e.args[1] == -1:
                continue
            for na, ty, op in sites(a, fn, skip_exp, skip_den):
                args = list(e.args)
                args[i] = na
                out.append((rebuild(e, args), ty, op))
    return out


def neg(a):
    if isinstance(a, sp.Mul) and a.args[0] == -1:
        rest = a.args[1:]
        return rest[0] if len(rest) == 1 else sp.Mul(*rest, evaluate=False)
    if a.is_Number:
        return -a
    if isinstance(a, sp.Mul) and a.args[0].is_Number:
        return sp.Mul(-a.args[0], *a.args[1:], evaluate=False)
    return sp.Mul(-1, a, evaluate=False)


def mk_add(terms):
    return terms[0] if len(terms) == 1 else sp.Add(*terms, evaluate=False)


# --------------------------------------------------- term-level operators
def fn_sign(e):
    if isinstance(e, sp.Add) and len(e.args) >= 2:
        for i in range(len(e.args)):
            args = list(e.args)
            args[i] = neg(args[i])
            yield sp.Add(*args, evaluate=False), "sign_error", "sign_flip"


def fn_drop(e):
    if isinstance(e, sp.Add) and len(e.args) >= 2:
        for i in range(len(e.args)):
            if e.args[i].has(C):
                continue
            rest = [a for j, a in enumerate(e.args) if j != i]
            yield mk_add(rest), "dropped_term", "drop_term"


def fn_arith(e):
    if isinstance(e, sp.Integer) and abs(e) >= 2:
        for d in (1, -1):
            n = e + d
            if n != 0 and abs(n) != 1:
                yield sp.Integer(n), "arithmetic_slip", "arithmetic_slip"


def top_only(fn, e):
    return list(fn(e))


# ------------------------------------------------ structure-level operators
def _exp_of(f):
    """(base, exponent) of a factor, reading 1/x^m as (x, -m)."""
    if isinstance(f, sp.Pow):
        b, n = f.args
        if n.is_Number:
            if isinstance(b, sp.Pow) and b.args[1].is_Number and n == -1:
                return b.args[0], -b.args[1]
            return b, n
    if f == X:
        return X, sp.Integer(1)
    return None


def fn_struct(e):
    # distribution to the first term only / FOIL slip
    if isinstance(e, sp.Mul):
        adds = [i for i, a in enumerate(e.args) if isinstance(a, sp.Add)]
        others = [a for a in e.args if not isinstance(a, sp.Add)]
        if len(adds) == 1 and others:
            A = e.args[adds[0]]
            m = others[0] if len(others) == 1 else sp.Mul(*others, evaluate=False)
            first = sp.Mul(m, A.args[0], evaluate=False)
            neg_mult = m == -1 or (others and others[0] == -1)
            yield (sp.Add(first, *A.args[1:], evaluate=False),
                   "sign_error" if neg_mult else "distribution_error", "distribute_first_only")
        if len(adds) == 2 and not others:
            A, B = e.args[adds[0]], e.args[adds[1]]
            if len(A.args) == 2 and len(B.args) == 2:
                yield (sp.Add(sp.Mul(A.args[0], B.args[0], evaluate=False),
                              sp.Mul(A.args[1], B.args[1], evaluate=False), evaluate=False),
                       "distribution_error", "foil_skip_cross")
        # exponent rules on products and quotients
        facs = [(i, _exp_of(f)) for i, f in enumerate(e.args)]
        facs = [(i, t) for i, t in facs if t is not None]
        for (i, (b1, n1)), (j, (b2, n2)) in itertools.combinations(facs, 2):
            if b1 != b2:
                continue
            if n1 > 0 and n2 > 0:
                new = sp.Pow(b1, n1 * n2)
            elif n1 > 0 > n2:
                new = sp.Pow(b1, sp.Rational(n1, -n2))
            elif n2 > 0 > n1:
                new = sp.Pow(b1, sp.Rational(n2, -n1))
            else:
                continue
            rest = [a for k, a in enumerate(e.args) if k not in (i, j)]
            yield sp.Mul(new, *rest, evaluate=False), "exponent_rule_error", "exponent_rule"
    if isinstance(e, sp.Pow):
        b, n = e.args
        if isinstance(b, sp.Pow) and b.args[1].is_Number and n.is_Number and n != -1:
            yield sp.Pow(b.args[0], b.args[1] + n, evaluate=False), "exponent_rule_error", "power_of_power_adds"
        if isinstance(b, sp.Add) and n == 2 and len(b.args) == 2:
            yield (sp.Add(sp.Pow(b.args[0], 2, evaluate=False), sp.Pow(b.args[1], 2, evaluate=False), evaluate=False),
                   "exponent_rule_error", "binomial_square_split")
    # fractions
    if isinstance(e, sp.Add):
        fr = []
        for i, a in enumerate(e.args):
            n_, d_ = a.as_numer_denom()
            if d_ != 1:
                fr.append((i, n_, d_))
        for (i, n1, d1), (j, n2, d2) in itertools.combinations(fr, 2):
            new = sp.Mul(sp.Add(n1, n2, evaluate=False), sp.Pow(sp.Add(d1, d2, evaluate=False), -1, evaluate=False),
                         evaluate=False)
            rest = [a for k, a in enumerate(e.args) if k not in (i, j)]
            yield mk_add([new] + rest), "fraction_error", "add_tops_and_bottoms"
    if isinstance(e, sp.Mul):
        for i, a in enumerate(e.args):
            if isinstance(a, sp.Add) and len(a.args) >= 2:
                for f in e.args:
                    if isinstance(f, sp.Pow) and f.args[1] == -1:
                        first = sp.Mul(a.args[0], f, evaluate=False)
                        yield (sp.Add(first, *a.args[1:], evaluate=False), "fraction_error", "divide_first_term_only")
                        break
    return


# ----------------------------------------------------- derivative operators
class Ctx:
    def __init__(self, target):
        self.target, self.count, self.applied = target, 0, None


def _opt(ctx, ty, thunk):
    """Register one flaw option at the current site; return result if selected."""
    if ctx.applied is None:
        ctx.count += 1
        if ctx.count - 1 == ctx.target:
            ctx.applied = ty
            return thunk()
    return None


def D(e, ctx, setup=False):
    def sub(a):
        if setup:
            return sp.Derivative(a, X) if a != X else sp.Derivative(X, X)
        return D(a, ctx)

    def subv(a):
        if a == X:
            return sp.Integer(1) if not setup else sp.Derivative(X, X)
        return sub(a)

    if not e.has(X):
        return sp.Integer(0)
    if e == X:
        return sp.Integer(1)
    if isinstance(e, sp.Add):
        return sp.Add(*[D(t, ctx, setup) for t in e.args])
    if isinstance(e, sp.Mul):
        const = [a for a in e.args if not a.has(X)]
        var = [a for a in e.args if a.has(X)]
        c = sp.Mul(*const)
        if len(var) == 1:
            return c * D(var[0], ctx, setup)
        dens = [a for a in var if isinstance(a, sp.Pow) and a.args[1].is_Number and a.args[1] < 0 and a.args[0].has(X)]
        if dens and len(dens) == 1 and len(var) >= 2:
            den_f = dens[0]
            den = den_f.args[0] ** (-den_f.args[1])
            num = sp.Mul(*[a for a in var if a is not den_f])
            dn, dd = sub(num), sub(den)
            for ty, th in (
                ("quotient_rule_error", lambda: (num * dd - dn * den) / den ** 2),
                ("quotient_rule_error", lambda: (dn * den - num * dd) / den),
                ("quotient_rule_error", lambda: dn / dd),
            ):
                r = _opt(ctx, ty, th)
                if r is not None:
                    return c * r
            return c * (dn * den - num * dd) / den ** 2
        f, g = var[0], sp.Mul(*var[1:])
        df, dg = subv(f), subv(g)
        r = _opt(ctx, "product_rule_error", lambda: df * dg)
        if r is not None:
            return c * r
        return c * (df * g + f * dg)
    if isinstance(e, (sp.Pow, sp.exp)):
        b, n = (sp.E, e.args[0]) if isinstance(e, sp.exp) else e.args
        if not n.has(X):
            if b == X:
                for ty, th in (("power_rule_error", lambda: n * X ** n),
                               ("power_rule_error", lambda: X ** (n - 1))):
                    r = _opt(ctx, ty, th)
                    if r is not None:
                        return r
                return n * X ** (n - 1)
            db = sub(b)
            r = _opt(ctx, "missing_chain_rule", lambda: n * b ** (n - 1))
            if r is not None:
                return r
            r = _opt(ctx, "power_rule_error", lambda: n * b ** n * db)
            if r is not None:
                return r
            return n * b ** (n - 1) * sub(b)
        if b == sp.E:
            dg = sub(n)
            if n != X:
                r = _opt(ctx, "exp_log_error", lambda: sp.exp(n))
                if r is not None:
                    return r
                r = _opt(ctx, "exp_log_error", lambda: n * sp.E ** (n - 1))
                if r is not None:
                    return r
            return e * dg
        return sp.diff(e, X)
    if isinstance(e, sp.log):
        g = e.args[0]
        dg = subv(g)
        r = _opt(ctx, "exp_log_error", lambda: dg)
        if r is not None:
            return r
        return dg / g
    if isinstance(e, (sp.sin, sp.cos, sp.tan)):
        g = e.args[0]
        comp = g != X
        dg = subv(g)
        if isinstance(e, sp.sin):
            correct = sp.cos(g) * dg
            opts = [("trig_derivative_error", lambda: -sp.cos(g) * dg)]
            if comp:
                opts.append(("missing_chain_rule", lambda: sp.cos(g)))
        elif isinstance(e, sp.cos):
            correct = -sp.sin(g) * dg
            opts = [("trig_derivative_error", lambda: sp.sin(g) * dg)]
            if comp:
                opts.append(("missing_chain_rule", lambda: -sp.sin(g)))
        else:
            correct = sp.sec(g) ** 2 * dg
            opts = [("trig_derivative_error", lambda: sp.sec(g) * dg),
                    ("trig_derivative_error", lambda: -sp.sec(g) ** 2 * dg)]
            if comp:
                opts.append(("missing_chain_rule", lambda: sp.sec(g) ** 2))
        for ty, th in opts:
            r = _opt(ctx, ty, th)
            if r is not None:
                return r
        return correct
    return sp.diff(e, X)


def derivative_candidates(problem, ref_text):
    expr = pm(problem["expr"])
    setup = pm(ref_text, False).has(sp.Derivative)
    dry = Ctx(-1)
    try:
        D(expr, dry, setup)
    except Exception:
        return []
    out = []
    for t in range(dry.count):
        ctx = Ctx(t)
        try:
            res = D(expr, ctx, setup)
        except Exception:
            continue
        if ctx.applied:
            out.append((to_student(res), ctx.applied, "derivative_" + ctx.applied.replace("_error", "")))
    return out


# ------------------------------------------------------ integral operators
def integral_candidates(problem, ref_text):
    E = pm(ref_text)
    body = E.subs(C, 0)
    terms = list(sp.Add.make_args(body))
    out = []

    def emit(new_terms, op):
        out.append((to_student(sp.Add(*new_terms) + C), "integration_error", op))

    for i, t in enumerate(terms):
        c, n = t.as_coeff_exponent(X)
        mono = c.is_Number and n.is_Number and n != 0 and t.free_symbols <= {X}
        if mono:
            rest = terms[:i] + terms[i + 1:]
            emit(rest + [c * n * X ** n], "integrate_forgot_divide")
            if n != 1:
                emit(rest + [c * n / (n - 1) * X ** n], "integrate_divide_old_exponent")
            emit(rest + [c * n * X ** (n - 1)], "integrate_differentiated")
        if t.has(sp.sin, sp.cos):
            rest = terms[:i] + terms[i + 1:]
            emit(rest + [-t], "integrate_trig_sign")
            sw = t.replace(sp.sin, lambda a: sp.cos(a)) if t.has(sp.sin) else t.replace(sp.cos, lambda a: sp.sin(a))
            emit(rest + [sw], "integrate_trig_swap")
        if t.has(sp.log):
            rest = terms[:i] + terms[i + 1:]
            emit(rest + [t.replace(sp.log, lambda a: 1 / a)], "integrate_ln_wrong")
    if any(s in problem["skills"] for s in ("u-substitution", "exponential integrals")):
        for s in (2, 3, 4, sp.Rational(1, 2), sp.Rational(1, 3)):
            emit([body * s], "integrate_scale_slip")
    return out


# ------------------------------------------------------ equation operators
def piece_text(pieces):
    return " or ".join(eq_to_student(tidy(l), tidy(r)) for l, r in pieces)


def pieces_of(text, evaluate=False):
    return [piece_eq(p, evaluate) for p in line_pieces(text)]


def equation_candidates(problem, k, ref, prev_text):
    out = []
    ref_text = ref[k]
    rp = pieces_of(ref_text)
    pp = pieces_of(prev_text)
    # term-level on the reference line
    for pi, (l, r) in enumerate(rp):
        for side in (0, 1):
            e = (l, r)[side]
            for fn in (fn_sign, fn_arith):
                for ne, ty, op in sites(e, fn, skip_exp=True):
                    new = list(rp)
                    new[pi] = (ne, r) if side == 0 else (l, ne)
                    out.append((piece_text(new), ty, op))
        if r.is_Number and r != 0:
            new = list(rp)
            new[pi] = (l, neg(r))
            out.append((piece_text(new), "sign_error", "sign_flip"))
    # structure-level on the previous line
    for pi, (l, r) in enumerate(pp):
        for side in (0, 1):
            e = (l, r)[side]
            for ne, ty, op in sites(e, fn_struct, skip_den=True):
                new = list(pp)
                new[pi] = (ne, r) if side == 0 else (l, ne)
                out.append((piece_text(new), ty, op))
    # one-sided operations on a single equation
    if len(pp) == 1:
        l, r = pp[0]
        le, re_ = pm(prev_text.split("=")[0]), pm(prev_text.split("=")[1])
        for side in (0, 1):
            s = (l, r)[side]
            if isinstance(s, sp.Add) and len(s.args) >= 2:
                for i, t in enumerate(s.args):
                    rest = mk_add([a for j, a in enumerate(s.args) if j != i])
                    new = (rest, r) if side == 0 else (l, rest)
                    out.append((piece_text([new]), "invalid_equation_step", "remove_term_one_side"))
                    # move across without changing the sign
                    other = (r, l)[side]
                    moved = sp.Add(other, t, evaluate=False)
                    new = (rest, moved) if side == 0 else (moved, rest)
                    out.append((piece_text([new]), "sign_error", "move_term_keep_sign"))
        coeff, rest_l = le.as_coeff_Mul()
        if coeff not in (1, -1) and le.has(X) and not le.is_Add:
            out.append((eq_to_student(rest_l, re_), "invalid_equation_step", "divide_one_side"))
        den = le.as_numer_denom()[1]
        if den != 1:
            out.append((eq_to_student(sp.expand(le * den), re_), "invalid_equation_step", "multiply_one_side"))
        # divide both sides by x (lost solution)
        try:
            lq, rq = sp.cancel(le / X), sp.cancel(re_ / X)
            if sp.fraction(lq)[1] == 1 and sp.fraction(rq)[1] == 1 and sp.simplify((le - re_).subs(X, 0)) == 0:
                out.append((eq_to_student(sp.expand(lq) if le != 0 else lq, sp.expand(rq)), "lost_solution", "divide_by_x"))
        except Exception:
            pass
    # square both sides and keep the extraneous root (last line of a radical problem)
    if "extraneous solutions" in problem["skills"] and k == len(ref) - 1 and k >= 1:
        full = solution_set(ref[k - 1])
        vals = sorted(full, key=lambda v: float(sp.N(v)))
        out.append((" or ".join(f"x = {to_student(v)}" for v in vals), "extraneous_solution", "keep_extraneous_root"))
    return out


# ------------------------------------------------------ expression operators
def expression_candidates(problem, k, ref, prev_text):
    typ = problem["type"]
    out = []
    ref_text = ref[k]
    refT = pm(ref_text, False)
    prevT = pm(prev_text, False)
    algebra = typ in ("simplify", "expand", "factor")
    if algebra or typ == "derivative":
        for ne, ty, op in top_only(fn_drop, refT):
            out.append((to_student(tidy(ne)), ty, op))
    if typ == "integral":
        for ne, ty, op in top_only(fn_drop, refT):
            out.append((to_student(tidy(ne)), ty, op))
    if algebra:
        for fn in (fn_sign, fn_arith):
            for ne, ty, op in sites(refT, fn, skip_exp=True):
                out.append((to_student(tidy(ne)), ty, op))
        if typ in ("simplify", "expand"):
            for ne, ty, op in sites(prevT, fn_struct, skip_den=True):
                out.append((to_student(tidy(ne)), ty, op))
    if typ == "derivative":
        out += derivative_candidates(problem, ref_text)
    if typ == "integral":
        out += integral_candidates(problem, ref_text)
    return out


def all_candidates(problem):
    ref = problem["reference_steps"]
    res = []
    for k in range(len(ref)):
        if problem["type"] == "solve":
            prev_text = problem["equation"] if k == 0 else ref[k - 1]
            cands = equation_candidates(problem, k, ref, prev_text)
        else:
            prev_text = problem["expr"] if k == 0 else ref[k - 1]
            cands = expression_candidates(problem, k, ref, prev_text)
        seen = set()
        for text, ty, op in cands:
            if text in seen or text.strip() == ref[k].strip():
                continue
            seen.add(text)
            res.append((k, text, ty, op))
    return res


# ------------------------------------------------------------- verification
def verified(problem, k, text) -> bool:
    ref = problem["reference_steps"]
    try:
        if problem["type"] == "solve":
            solution_set(text)  # must have a finite real solution set
        else:
            e = pm(text)
            if e.has(sp.zoo, sp.nan, sp.oo):
                return False
        return not lines_equivalent(problem, text, ref[k])
    except Exception:
        return False


def finish_line(problem, text):
    """One more line that follows correctly from the wrong line, or None."""
    t = problem["type"]
    try:
        if t == "solve":
            if all(piece_eq(p)[0] == X and not piece_eq(p)[1].has(X) for p in line_pieces(text)):
                return None
            s = solution_set(text)
            if len(s) == 0:
                return None
            vals = sorted(s, key=lambda v: float(sp.N(v)))
            return " or ".join(f"x = {to_student(v)}" for v in vals)
        e = pm(text)
        if t == "derivative":
            new = e.doit() if e.has(sp.Derivative) else None
        elif t == "expand":
            new = sp.expand(e)
        elif t == "factor":
            new = sp.factor(e)
        elif t == "simplify":
            new = sp.simplify(e)
        else:
            new = None
        if new is None or new == e:
            return None
        return to_student(new)
    except Exception:
        return None


# ----------------------------------------------------------------- main
def build(seed=SEED, cap=CAP_PER_TYPE):
    rng = random.Random(seed)
    bank = json.loads(BANK.read_text())
    pool = defaultdict(lambda: defaultdict(list))  # type -> problem -> candidates
    for p in bank:
        for k, text, ty, op in all_candidates(p):
            if verified(p, k, text):
                pool[ty][p["id"]].append((p, k, text, op))
    cases, seen = [], set()

    def add_case(**kw):
        key = (kw["problem_id"], tuple(kw["steps"]))
        if key in seen:
            return False
        seen.add(key)
        cases.append(kw)
        return True

    stats = {}
    for ty in sorted(pool):
        per = pool[ty]
        for pid in per:
            rng.shuffle(per[pid])
        pids = sorted(per)
        rng.shuffle(pids)
        picked = 0
        stats[ty] = sum(len(v) for v in per.values())
        while picked < cap and any(per[p] for p in pids):
            for pid in pids:
                if picked >= cap:
                    break
                if not per[pid]:
                    continue
                p, k, text, op = per[pid].pop()
                ref = p["reference_steps"]
                extra = finish_line(p, text)
                styles = [rng.choice(["continued", "truncated"])]
                if stats[ty] < cap and extra:  # rare type: use both styles
                    styles = ["truncated", "continued"]
                for style in styles:
                    steps = ref[:k] + [text]
                    if style == "continued":
                        if not extra:
                            style = "truncated"
                        else:
                            steps = steps + [extra]
                    if add_case(problem_id=p["id"], kind="error", steps=steps, expected_first_error_index=k,
                                expected_type=ty, expected_final_status="incorrect", operator=op, style=style):
                        picked += 1
    # correct and incomplete cases
    for p in bank:
        add_case(problem_id=p["id"], kind="correct", steps=list(p["reference_steps"]), expected_first_error_index=None,
                 expected_type=None, expected_final_status="correct", operator=None, style="reference")
    for p in bank:
        ref = p["reference_steps"]
        for j in range(1, len(ref)):
            try:
                unfinished = not is_finished(p, ref[j - 1])
            except Exception:
                unfinished = False
            if p["type"] in ("simplify", "integral"):
                unfinished = False
            if unfinished:
                add_case(problem_id=p["id"], kind="incomplete", steps=ref[:j], expected_first_error_index=None,
                         expected_type=None, expected_final_status="incomplete", operator=None, style="prefix")
    rng.shuffle(cases)
    for i, c in enumerate(cases):
        c["id"] = f"case-{i + 1:04d}"
    return cases, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--cap", type=int, default=CAP_PER_TYPE)
    a = ap.parse_args()
    cases, stats = build(a.seed, a.cap)
    ordered = ["id"] + [k for k in cases[0] if k != "id"]
    with OUT.open("w") as f:
        for c in cases:
            f.write(json.dumps({k: c[k] for k in ordered}, ensure_ascii=False) + "\n")
    kinds = Counter(c["kind"] for c in cases)
    types = Counter(c["expected_type"] for c in cases if c["kind"] == "error")
    print(f"wrote {len(cases)} cases to {OUT} (seed {a.seed})")
    print("kinds:", dict(kinds))
    print("error cases per type (selected / available):")
    for ty, n in sorted(types.items()):
        print(f"  {ty:24s} {n:4d} / {stats[ty]}")
    print("styles:", dict(Counter(c["style"] for c in cases if c["kind"] == "error")))


if __name__ == "__main__":
    main()
