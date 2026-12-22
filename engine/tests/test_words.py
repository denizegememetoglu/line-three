"""The words shown for a wrong line: about this step, short, and never the fix."""
import json
import re
from pathlib import Path

import pytest

from line_three_engine import api, hints as H

ROOT = Path(__file__).resolve().parents[2]
PROBLEMS = {p["id"]: p for p in json.loads((ROOT / "data" / "problems.json").read_text(encoding="utf-8"))}
DEMO = json.loads((ROOT / "data" / "demo_cases.json").read_text(encoding="utf-8"))


def S(expr):
    return {"type": "simplify", "expr": expr}


def D(expr):
    return {"type": "derivative", "expr": expr}


def E(equation):
    return {"type": "solve", "equation": equation}


# (problem, steps, the fix as text the student must work out themselves)
CASES = [(PROBLEMS[c["problem_id"]], c["steps"], []) for c in DEMO] + [
    (S("3x + 6 - 2(x - 1)"), ["3x + 6 - 2x - 2"], ["+2", "+ 2", "x + 8"]),
    (S("-(x-3) + x"), ["-x - 3 + x"], ["+3", "+ 3"]),
    (S("5x - (2x + 7)"), ["5x - 2x + 7"], ["-7", "- 7", "3x - 7"]),
    ({"type": "expand", "expr": "3(x+2)"}, ["3x + 2"], ["3x + 6"]),
    ({"type": "expand", "expr": "(x+3)^2"}, ["x^2 + 9"], ["6x", "x^2 + 6x + 9"]),
    ({"type": "expand", "expr": "(x+1)(x+2)"}, ["x^2 + 3x"], ["x^2 + 3x + 2"]),
    (S("x^3 + x^2 + 2x + 1"), ["x^3 + x^2 + 1"], ["2x"]),
    (S("x + 7 + 7"), ["x + 12"], ["14"]),
    (S("x^2 * x^3"), ["x^6"], ["x^5"]),
    (S("(x^2)^3"), ["x^5"], ["x^6"]),
    (S("(6x - 4)/2"), ["3x - 4"], ["3x - 2"]),
    (S("1/x + 1/(x+1)"), ["2/(2x+1)"], ["(2x+1)/(x(x+1))", "2x+1"]),
    (S("(x+3)/x"), ["3"], ["1 + 3/x"]),
    (S("x^2 + x^3 + x^2"), ["x^7"], ["x^3 + 2x^2"]),
    (D("x^5 - 3x^2"), ["5x^4 - 3x"], ["6x"]),
    (D("x^3 + 2x"), ["3x^2 - 2"], ["3x^2 + 2"]),
    (D("sin(3x^2)"), ["cos(3x^2)"], ["6x"]),
    (D("x^2 sin(x)"), ["2x cos(x)"], ["2x sin(x) + x^2 cos(x)"]),
    (D("x/(x^2+1)"), ["(x^2 + 1 + x*2x)/(x^2+1)^2"], ["1 - x^2"]),
    (D("cos(x)"), ["sin(x)"], ["-sin(x)"]),
    (D("ln(x^2+1)"), ["1/(x^2+1)"], ["2x/(x^2+1)"]),
    (D("3^x"), ["x 3^(x-1)"], ["ln(3)", "3^x ln"]),
    ({"type": "integral", "expr": "x^2"}, ["x^3 + C"], ["x^3/3"]),
    ({"type": "integral", "expr": "cos(2x)"}, ["sin(2x) + C"], ["sin(2x)/2"]),
    (E("2x - 6 = x + 4"), ["2x = x + 4"], ["x + 10", "x = 10"]),
    (E("x + 5 = 9"), ["x = 14"], ["x = 4"]),
    (E("x^2 = 3x"), ["x = 3"], ["x = 0"]),
    (E("x^2 - 5x + 6 = 0"), ["(x - 2)(x - 3) = 0", "x = -2 or x = -3"], ["x = 2", "x = 3"]),
    (E("sqrt(x+2) = x"), ["x + 2 = x^2", "x = 2 or x = -1"], ["x = 2`"]),
]
IDS = [f"{i}-{steps[-1]}" for i, (_, steps, _) in enumerate(CASES)]


def texts(problem, steps):
    res = [api.check_solution(problem, steps, level) for level in (1, 2, 3)]
    d = res[0]["diagnosis"]
    assert d, (problem, steps)
    return d, res


def squash(s):
    return re.sub(r"\s+", "", s)


def sentences(text):
    plain = re.sub(r"`[^`]*`", "M", text)
    return [s for s in re.split(r"(?<=[.?])\s+", plain) if s]


@pytest.mark.parametrize("problem,steps,fix", CASES, ids=IDS)
def test_no_text_states_the_fix(problem, steps, fix):
    d, res = texts(problem, steps)
    own = [problem.get("expr") or problem.get("equation")] + steps
    for t in [d["label"], d["explanation_marked"]] + [r["hint_marked"] for r in res]:
        assert not api.spoiler_check(problem, t)["spoiler"], t
        said = t
        for line in own:          # repeating a whole line the student can already see is not a leak
            said = said.replace(f"`{line}`", "that line")
        for f in fix:
            assert not re.search(re.escape(squash(f)) + r"(?!\d)", squash(said)), (f, said)


@pytest.mark.parametrize("problem,steps,fix", CASES, ids=IDS)
def test_short_filled_and_marked(problem, steps, fix):
    d, res = texts(problem, steps)
    pairs = [(d["explanation"], d["explanation_marked"])] + [(r["hint"], r["hint_marked"]) for r in res]
    for plain, marked in pairs:
        assert plain == marked.replace("`", "")
        assert marked.count("`") % 2 == 0, marked
        assert not re.search(r"[{}]|\bNone\b|``|  |!|—|–", marked), marked
        assert 1 <= len(sentences(marked)) <= 2, marked
        assert all(len(s.split()) <= 22 for s in sentences(marked)), marked
    assert len({r["hint"] for r in res}) == 3


def test_opening_example():
    d, res = texts(S("3x + 6 - 2(x - 1)"), ["3x + 6 - 2x - 2"])
    assert d["type"] == "sign_error"
    assert d["explanation"] == "The minus in front of the bracket belongs to everything inside it."
    assert res[0]["hint"] == "Look at the step where you opened -2(x - 1)."
    assert "-5x + 20" in res[1]["hint"]
    assert res[2]["hint_marked"] == "What does `-2` do to the `-1` inside `(x - 1)`?"


def test_examples_avoid_the_students_numbers():
    _, res = texts(S("3x + 20 - 5(x - 4)"), ["3x + 20 - 5x - 20"])
    assert "-5(x - 4)" not in res[1]["hint"]


@pytest.mark.parametrize("problem,steps", [
    ({"type": "factor", "expr": "x^2 - 4"}, ["x^3 + 1"]),                                # unknown
    ({"type": "expand", "expr": "(2x - 1)(x^2 + x + 3)"}, ["2x^3 + 2x^2 + 6x - x^2 + x + 3"]),  # two slips
])
def test_low_confidence_names_no_cause(problem, steps):
    d, res = texts(problem, steps)
    assert d["confidence"] < H.LOW_CONFIDENCE
    assert d["label"] == H.UNSURE_LABEL
    assert d["explanation"] == "This line does not follow from the problem, and I cannot tell which step slipped."
    for r in res:
        assert not re.search(r"(?i)\bsign\b|minus|bracket|dropped|missing", r["hint"]), r["hint"]


def test_a_missing_part_is_not_claimed_when_nothing_is_missing():
    d, _ = texts(PROBLEMS["alg-simplify-06"], ["4x^3/(2x) - 3x^2/(2x)"])
    assert d["type"] == "dropped_term"          # diagnosis unchanged, the words stay careful
    assert d["label"] == H.UNSURE_LABEL


def test_incomplete_hint_keeps_both_fields():
    r = api.check_solution(D("sin(3x^2)"), ["cos(3x^2) * d/dx(3x^2)"])
    assert r["final_status"] == "incomplete" and r["hint"] == r["hint_marked"]
    r = api.check_solution(D("x^3"), ["3x^2"])
    assert r["hint"] is None and r["hint_marked"] is None
