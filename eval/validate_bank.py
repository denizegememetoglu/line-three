"""Validate data/problems.json with SymPy, independent of the engine.

Checks per problem: schema, every reference line equivalent to the target,
final form (expanded / factored / no Derivative / isolated / has C), and
answer == last line. If the real engine is present it also asserts the
engine marks every reference solution "correct" (skipped for the stub).

Exit code is non-zero on any failure.
"""
from __future__ import annotations

import json
import sys
from collections import Counter

from mlib import ROOT, C, is_finished, line_matches, pm, target_of

BANK = ROOT / "data" / "problems.json"
TOPICS = {"algebra", "equations", "derivatives", "integrals"}
TYPES = {"simplify", "expand", "factor", "solve", "derivative", "integral"}
TOPIC_OF = {"simplify": "algebra", "expand": "algebra", "factor": "algebra", "solve": "equations",
            "derivative": "derivatives", "integral": "integrals"}
FIELDS = {"id": str, "topic": str, "type": str, "title": str, "prompt": str, "var": str,
          "difficulty": int, "reference_steps": list, "answer": str, "skills": list}


def check_schema(p: dict) -> list[str]:
    errs = []
    for k, t in FIELDS.items():
        if k not in p:
            errs.append(f"missing field {k}")
        elif not isinstance(p[k], t):
            errs.append(f"field {k} should be {t.__name__}")
    if "expr" not in p or "equation" not in p:
        errs.append("expr and equation keys must both be present (null where unused)")
        return errs
    if p.get("topic") not in TOPICS:
        errs.append("bad topic")
    if p.get("type") not in TYPES:
        errs.append("bad type")
    elif TOPIC_OF[p["type"]] != p.get("topic"):
        errs.append("topic does not match type")
    if p.get("difficulty") not in (1, 2, 3):
        errs.append("difficulty must be 1, 2 or 3")
    if p.get("type") == "solve":
        if not isinstance(p.get("equation"), str) or p["equation"].count("=") != 1:
            errs.append("solve needs equation 'lhs = rhs'")
        if p.get("expr") is not None:
            errs.append("solve must have expr null")
    else:
        if not isinstance(p.get("expr"), str) or not p["expr"].strip():
            errs.append("expr required")
        if p.get("equation") is not None:
            errs.append("equation must be null for non-solve")
    steps = p.get("reference_steps", [])
    if not steps or not all(isinstance(s, str) and s.strip() for s in steps):
        errs.append("reference_steps must be non-empty strings")
    elif p.get("answer") != steps[-1]:
        errs.append("answer must equal the last reference step")
    if not all(isinstance(s, str) for s in p.get("skills", [])) or not p.get("skills"):
        errs.append("skills must be a non-empty list of strings")
    return errs


def check_math(p: dict) -> list[str]:
    errs = []
    steps = p["reference_steps"]
    try:
        target = target_of(p)
    except Exception as exc:
        return [f"cannot compute target: {exc}"]
    squares = p["type"] == "solve" and "squaring" in p["skills"]
    for i, s in enumerate(steps):
        last = i == len(steps) - 1
        try:
            ok = line_matches(p, s, target, allow_superset=squares and not last)
        except Exception as exc:
            errs.append(f"line {i} '{s}' failed to evaluate: {exc}")
            continue
        if not ok:
            errs.append(f"line {i} '{s}' is not equivalent to the target")
    try:
        if not is_finished(p, steps[-1]):
            errs.append(f"final line '{steps[-1]}' is not in the asked form")
        if p["type"] == "integral" and not pm(steps[-1]).has(C):
            errs.append("integral answer should include + C")
    except Exception as exc:
        errs.append(f"final form check failed: {exc}")
    return errs


def main() -> int:
    bank = json.loads(BANK.read_text())
    failures = 0
    ids = [p.get("id") for p in bank]
    if len(set(ids)) != len(ids):
        print("FAIL duplicate ids", [k for k, v in Counter(ids).items() if v > 1])
        failures += 1
    for p in bank:
        errs = check_schema(p)
        if not errs:
            errs = check_math(p)
        if errs:
            failures += 1
            print(f"FAIL {p.get('id')}: " + "; ".join(errs))
    counts = Counter(p["type"] for p in bank)
    print(f"{len(bank)} problems:", dict(counts))
    need = {"simplify": 6, "expand": 5, "factor": 6, "solve": 12, "derivative": 13, "integral": 7}
    if dict(counts) != need:
        print("FAIL counts differ from the plan", need)
        failures += 1
    if "deriv-chain-02" not in ids or "eq-quad-02" not in ids:
        print("FAIL demo problems missing")
        failures += 1

    # optional engine check
    from line_three_engine import api
    ver = api.engine_info()["version"]
    if ver == "0.0.1-stub":
        print("engine check SKIPPED: engine is the stub (0.0.1-stub)")
    else:
        bad = 0
        for p in bank:
            res = api.check_solution(p, p["reference_steps"])
            if res.get("final_status") != "correct":
                bad += 1
                print(f"FAIL engine {ver} marks {p['id']} as {res.get('final_status')}: "
                      f"{[s['status'] for s in res.get('steps', [])]}")
        failures += bad
        print(f"engine {ver}: {len(bank) - bad}/{len(bank)} reference solutions marked correct")
    print("RESULT:", "FAILED" if failures else "all problems valid")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
