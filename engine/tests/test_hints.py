"""Hint and explanation text quality: three distinct levels, kind style, no spoilers, focus pointed at."""
import json
import re
from pathlib import Path

import pytest

from line_three_engine import api, hints as H
from line_three_engine.spoiler import spoiler_check

PROBLEMS = {p["id"]: p for p in json.loads(
    (Path(__file__).resolve().parents[2] / "data" / "problems.json").read_text(encoding="utf-8"))}

CASES = [
    ("eq-linear-01", ["4x = 15"]),
    ("eq-linear-04", ["2(-2x - 1) = 3x + 6"]),
    ("alg-simplify-04", ["(x+1)/(x(x+1)) + x/(x(x+1))", "(3x + 1)/((x*(x + 1)))"]),
    ("eq-quad-03", ["(2x - 1)(x + 2) = 0", "x = 1/2 or x = -3"]),
    ("alg-expand-02", ["x^2 + 3^2"]),
    ("alg-simplify-05", ["3(x + 2) - (2x - 1)"]),
    ("deriv-chain-03", ["1/(x^2 + 1) * d/dx(x^2 + 1)", "1/(x^2 + 1) * 2x", "2x"]),
    ("int-power-01", ["C + 6x^3/3 - 4x^2/2"]),
    ("alg-simplify-06", ["4x^3/(2x) - 2x^2/(2x)", "-x"]),
    ("deriv-exp-01", ["5exp(2x)"]),
    ("deriv-chain-03", ["d/dx(x^2 + 1)"]),
    ("alg-simplify-03", ["x^5 / x^4", "x^(5/4)"]),
    ("alg-expand-04", ["2x * x^2 - 2x * 3x + 2x * 4", "2x*x^2 - 6x + 8x"]),
    ("eq-radical-01", ["x + 2 = x^2", "(x - 2)(x + 1) = 0", "x = -1 or x = 2"]),
    ("alg-simplify-04", ["(x+1)/(x(x+1)) + x/(x(x+1))", "(x + x + 1)/(x*(x + 1) + x*(x + 1))", "(x + 1/2)/(x*(x + 1))"]),
    ("int-exp-01", ["4 * (1/3) e^(3x) + C", "C + 4exp(3x)"]),
    ("int-usub-01", ["C - sin(x^2)"]),
    ("int-usub-01", ["C + cos(x^2)"]),
    ("int-power-01", ["6 x^3/3 - 4 x^2/2 + 5x + C", "C + 2x^3 + x"]),
    ("int-usub-02", ["(1/2) (x^2 + 1)^4/4 + C", "C + (x^2 + 1)^4/4"]),
    ("int-power-02", ["C + x^4/4 + 1/x"]),
    ("eq-radical-01", ["x + 2 = x^2", "2 = x^2"]),
    ("eq-quad-06", ["x^3 - 4x = 0", "x(x - 2)(x + 2) = 0", "x^2 - 4 = 0"]),
    ("eq-quad-02", ["x = 5"]),
    ("deriv-chain-02", ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2)"]),
    ("deriv-chain-01", ["5(2x + 1)^4 d/dx(2x + 1)", "5(2x + 1)^4 * 2", "5(2x + 1)^4"]),
    ("deriv-combo-01", ["d/dx(x^2) e^(3x) + x^2 d/dx(e^(3x))", "3x^2*exp(3x) + x*exp(3x)"]),
    ("deriv-quotient-01", ["(d/dx(x)(x^2 + 1) - x d/dx(x^2 + 1))/(x^2 + 1)^2", "(-2x^3 + x^2 + 1)/(x^2 + 1)^2"]),
    ("deriv-product-01", ["sin(x)*d/dx(x^2)"]),
    ("deriv-product-02", ["d/dx(x) ln(x) + x d/dx(ln(x))", "1/x"]),
    ("deriv-quotient-02", ["d/dx(sin(x))/d/dx(x)"]),
    ("eq-quad-03", ["(x + 2)*(2x + 1) = 0", "x = -2 or x = -1/2"]),
    ("eq-linear-02", ["2x - 6 = x + 4", "-6 = x + 4"]),
    ("eq-rational-01", ["3 = (x - 2) + 1", "3 = x - 1", "x = -4"]),
    ("alg-simplify-06", ["4x^3/(2x) - 2x^2/(2x)", "2x^2 + x"]),
    ("deriv-combo-02", ["d/dx(sin(x)) cos(2x) + sin(x) d/dx(cos(2x))", "2sin(x)*sin(2x) + cos(x)*cos(2x)"]),
    ("deriv-trig-01", ["sec^2(4x) d/dx(4x)", "sec^2(4x) * 4", "4sec(4x)"]),
    ("alg-factor-04", ["2x^2 - 6x + x - 3", "x - 3"]),
]


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def _well_formed(text: str):
    assert text and text.strip() == text
    assert text[0].isupper() or text[0] in "`({0123456789-", text
    assert text.endswith((".", "?")), text
    assert "—" not in text and "–" not in text, text
    assert "  " not in text, text


@pytest.mark.parametrize("pid,steps", CASES, ids=[f"{p}-{i}" for i, (p, _) in enumerate(CASES)])
def test_three_distinct_safe_levels(pid, steps):
    problem = PROBLEMS[pid]
    res = [api.check_solution(problem, steps, lvl) for lvl in (1, 2, 3)]
    for r in res:
        assert r["final_status"] == "incorrect", r["final_status"]
        assert r["diagnosis"] is not None
    texts = [r["hint_marked"] for r in res]
    for lvl, t in enumerate(texts, 1):
        _well_formed(t)
        assert not spoiler_check(problem, t)["spoiler"], t
        assert t != H.generic_hint(lvl), f"level {lvl} was replaced by the generic fallback"
    assert len(set(texts)) == 3, texts
    d = res[0]["diagnosis"]
    _well_formed(d["explanation_marked"])


def test_every_type_has_a_name_and_a_ladder():
    from tests.test_engine import DIAG
    types = {t for t, _, _ in DIAG} | {"power_rule_error", "missing_chain_rule", "product_rule_error",
                                       "quotient_rule_error", "trig_derivative_error", "exp_log_error", "unknown"}
    assert types == set(H.LABELS) == set(H.BUILDERS)
    assert len(types) == 17


def test_fixed_texts_are_well_formed():
    for key, tpl in H.INCOMPLETE.items():
        assert len(tpl) == 3 and len(set(tpl)) == 3, key
        for t in tpl:
            _well_formed(t)
    for t in H.GENERIC + (H.GENERIC_EXPLANATION,):
        _well_formed(t)


# ---- the ladder points at the student's own work and never at the fix
def test_explanations_do_not_give_the_fix_away():
    from tests.test_diagnosis2 import CASES
    seen = 0
    for typ, problem, steps in CASES:
        r = api.check_solution(problem, steps)
        d = r["diagnosis"]
        assert d, (problem, steps)
        assert not api.spoiler_check(problem, d["explanation_marked"])["spoiler"], d["explanation_marked"]
        seen += 1
    assert seen >= 25


def test_chain_rule_explanation_does_not_name_the_missing_factor():
    r = api.check_solution({"type": "derivative", "expr": "sin(3x^2)", "var": "x"}, ["cos(3x^2)"])
    for level in (1, 2, 3):
        h = api.check_solution({"type": "derivative", "expr": "sin(3x^2)", "var": "x"}, ["cos(3x^2)"], level)["hint"]
        assert "6x" not in h
    assert "6x" not in r["diagnosis"]["explanation"]
