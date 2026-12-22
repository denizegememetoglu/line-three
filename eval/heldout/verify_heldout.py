#!/usr/bin/env python
"""Independent SymPy verification of every held-out label.

Uses only parse_math from the engine parser (text -> SymPy). All equivalence,
finished-form and solution-set logic here is written separately from the
engine. Checks:
  correct    : every line equivalent, last line finished
  incorrect  : lines before first_wrong_index equivalent, that line is not
  incomplete : every line equivalent, last line unfinished
and that every new problem's reference steps pass as 'correct'.
Writes verification.json; exit code 1 on any failure.
"""
import json
import random
import re
import sys
from pathlib import Path

import sympy as sp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "engine"))
from line_three_engine.parse import parse_math  # noqa: E402

X = sp.Symbol("x")
C = sp.Symbol("C")
BANK = {p["id"]: p for p in json.load(open(ROOT / "data" / "problems.json"))}


def P(s, ev=True):
    return parse_math(s, "x", evaluate=ev)


def num_eq(a, b, pts=None):
    """numeric equivalence at random real points (skips points where either side is non-real/undefined)."""
    rng = random.Random(12345)
    good = 0
    for _ in range(40):
        v = rng.uniform(0.3, 3.2) * rng.choice([1, 1, -1])
        try:
            va = complex(sp.N(a.subs(X, v), 30))
            vb = complex(sp.N(b.subs(X, v), 30))
        except Exception:
            continue
        if any(map(lambda z: z != z or abs(z) > 1e12, (va, vb))):
            continue
        if abs(va.imag) > 1e-9 or abs(vb.imag) > 1e-9:
            continue
        if abs(va - vb) > 1e-7 * max(1, abs(va), abs(vb)):
            return False
        good += 1
    return good >= 4


def equiv(a, b):
    if sp.simplify(a - b) == 0:
        return True
    return num_eq(a, b)


STRIP = re.compile(r"^\s*(?:f'\(x\)|y'|dy/dx|F\(x\))\s*=\s*|^\s*=\s*")


def clean(s):
    s = STRIP.sub("", s)
    return re.sub(r"\+\s*c\s*$", "+ C", s)  # lowercase constant in integrals (engine layer reads it; parse_math does not)


def valid_expr_line(ptype, expr, s):
    s = clean(s)
    e = P(s)
    if ptype == "derivative":
        target = sp.diff(expr, X)
        e = e.doit() if hasattr(e, "doit") else e
        return equiv(e, target)
    if ptype == "integral":
        e = e.subs(C, 0)
        Xr = sp.Symbol("x", real=True)
        d = sp.diff(e.xreplace({X: Xr}), Xr).xreplace({Xr: X})
        return equiv(d, expr)
    return equiv(e, expr)


def finished_expr(ptype, expr, ans, s):
    s = clean(s)
    if ptype == "derivative":
        return "d/dx" not in s
    if ptype == "integral":
        return "∫" not in s and "int(" not in s
    u = P(s, False)
    ev = P(s)
    ops_u, ops_e = sp.count_ops(u), sp.count_ops(ev)
    if ptype == "expand":
        return ev == sp.expand(ev) and ops_u == ops_e
    if ptype == "factor":
        args = sp.Mul.make_args(u)
        total = 0
        for a in args:
            if a.is_Number:
                continue
            b, m = a.as_base_exp()
            if not m.is_Integer or m < 1:
                return False
            cc, fl = sp.factor_list(b)
            if len(fl) != 1 or fl[0][1] != 1 or abs(cc) != 1:
                return False
            total += int(m)
        want = sum(m for _, m in sp.factor_list(expr)[1])
        return total == want
    if ptype == "simplify":
        return sp.count_ops(u) <= sp.count_ops(P(ans, False)) and ops_u == ops_e
    raise ValueError(ptype)


# ---- solve helpers
def split_parts(s):
    s = s.strip()
    s = re.sub(r"\s+or\s+", "|", s)
    parts = []
    for chunk in s.split("|"):
        chunk = chunk.strip()
        m = re.match(r"^x\s*=\s*(.+)$", chunk)
        if chunk.count("=") > 1 and "," in chunk:
            parts.extend(q.strip() for q in chunk.split(","))
        elif m and "," in m.group(1):
            for v in m.group(1).split(","):
                parts.append("x = " + v.strip())
        else:
            parts.append(chunk)
    out = []
    for p in parts:
        if "no solution" in p:
            continue
        if "±" in p or "+-" in p:
            q = p.replace("+-", "±")
            out.append(q.replace("±", "+"))
            out.append(q.replace("±", "-"))
        else:
            out.append(p)
    return out


def eqsol(part):
    lhs, rhs = part.split("=")
    expr = P(lhs) - P(rhs)
    return sp.solveset(expr, X, sp.S.Reals)


def sol_set(line):
    out = sp.S.EmptySet
    for part in split_parts(line):
        out = out | eqsol(part)
    return out


def is_root_list(line):
    parts = split_parts(line)
    if not parts:
        return True
    for p in parts:
        m = re.match(r"^x\s*=\s*(.+)$", p.strip())
        if not m or P(m.group(1)).has(X):
            return False
    return True


def solve_finished(line):
    if not is_root_list(line):
        return False
    for p in split_parts(line):
        rhs = p.split("=", 1)[1]
        u, e = P(rhs, False), P(rhs)
        if sp.count_ops(u) != sp.count_ops(e):
            # allow written radicals/negatives that SymPy counts differently only if radsimp/nsimplify agree
            a = sp.radsimp(sp.together(u))
            if sp.count_ops(a) < sp.count_ops(u) and sp.srepr(a) != sp.srepr(u):
                return False
            if e != u and sp.count_ops(u) > sp.count_ops(e) + 0 and not (u.is_Pow or u.is_Mul and u.could_extract_minus_sign()):
                return False
    return True


def valid_solve_line(orig, s):
    s = s.strip()
    base = sol_set(orig)
    if is_root_list(s) or "=" not in s:
        return sol_set(s) == base
    got = sol_set(s)
    return base.is_subset(got)


def check_attempt(problem, steps):
    """returns (valid flags list, finished bool)"""
    t = problem["type"]
    flags = []
    if t == "solve":
        for s in steps:
            flags.append(bool(valid_solve_line(problem["equation"], s)))
        return flags, solve_finished(steps[-1])
    expr = P(problem["expr"])
    for s in steps:
        flags.append(bool(valid_expr_line(t, expr, s)))
    return flags, finished_expr(t, expr, problem["answer"], steps[-1])


def judge(problem, row):
    steps = row["steps"]
    try:
        flags, fin = check_attempt(problem, steps)
    except Exception as e:  # parse failure etc
        return False, f"exception {type(e).__name__}: {e}"
    st = row["expected_status"]
    if st == "correct":
        ok = all(flags) and fin
    elif st == "incomplete":
        ok = all(flags) and not fin
    else:
        k = row["first_wrong_index"]
        ok = all(flags[:k]) and not flags[k]
    return ok, f"flags={flags} finished={fin}"


def main():
    fails = []
    n = 0
    # reference solutions of new problems
    seen = set()
    rows = [json.loads(l) for l in open(HERE / "heldout_cases.jsonl")]
    for r in rows:
        p = r.get("problem") or BANK[r["problem_id"]]
        if "problem" in r and p["id"] not in seen:
            seen.add(p["id"])
            ref = {"expected_status": "correct", "steps": p["reference_steps"]}
            ok, info = judge(p, ref)
            n += 1
            if not ok:
                fails.append((p["id"] + " (reference)", info))
        ok, info = judge(p, r)
        n += 1
        if not ok:
            fails.append((r["id"], r["steps"], r["expected_status"], r["first_wrong_index"], info))
    res = {"checked": n, "new_problems": len(seen), "failures": [list(map(str, f)) for f in fails]}
    json.dump(res, open(HERE / "verification.json", "w"), indent=1, ensure_ascii=False)
    print("checked", n, "failures", len(fails))
    for f in fails:
        print(f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
