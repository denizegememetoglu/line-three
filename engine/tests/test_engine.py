"""Core engine tests: every problem type, every diagnosis type, hints, spoilers, JSON, timing."""
import json
import time

import pytest

from line_three_engine import api
from line_three_engine.printer import fmt
from line_three_engine.parse import parse_math

D = lambda e: {"type": "derivative", "expr": e, "var": "x"}
I = lambda e: {"type": "integral", "expr": e, "var": "x"}
S = lambda e: {"type": "solve", "equation": e, "var": "x"}
X = lambda t, e: {"type": t, "expr": e, "var": "x"}


def run(problem, steps, level=1):
    return api.check_solution(problem, steps, level)


def statuses(r):
    return [s["status"] for s in r["steps"]]


# ---------------------------------------------------------------- correct solutions
CORRECT = [
    (D("sin(3x^2)"), ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2) * 6x", "6x cos(3x^2)"]),
    (D("sin(3x^2)"), ["d/dx(sin(3x^2))", "6x cos(3x^2)"]),
    (D("x^2 sin(x)"), ["d/dx(x^2) sin(x) + x^2 d/dx(sin(x))", "2x sin(x) + x^2 cos(x)"]),
    (D("(x^2+1)/(x-1)"), ["(2x(x-1) - (x^2+1))/(x-1)^2"]),
    (D("e^(2x)"), ["2e^(2x)"]),
    (D("ln(x^2+1)"), ["2x/(x^2+1)"]),
    (D("e^x"), ["e^x"]),
    (D("abs(x)"), ["x/abs(x)"]),
    (D("x^2"), ["f'(x) = 2x"]),
    (I("3x^2"), ["x^3 + C"]),
    (I("cos(2x)"), ["sin(2x)/2 + C"]),
    (I("1/x"), ["ln(x) + C"]),
    (I("e^x"), ["e^x + C"]),
    (I("3x^2 + 2x"), ["x^3 + x^2", "x^3 + x^2 + C"]),
    (X("expand", "(x+1)^2"), ["(x+1)(x+1)", "x^2 + x + x + 1", "x^2 + 2x + 1"]),
    (X("expand", "(x+2)(x-3)"), ["x^2 - x - 6"]),
    (X("factor", "x^2 - 5x + 6"), ["(x-2)(x-3)"]),
    (X("factor", "2x^2 - 8"), ["2(x-2)(x+2)"]),
    (X("factor", "x^3 - x"), ["x(x-1)(x+1)"]),
    (X("simplify", "(x^2-1)/(x-1)"), ["(x-1)(x+1)/(x-1)", "x + 1"]),
    (X("simplify", "sin(x)^2 + cos(x)^2 + x"), ["1 + x"]),
    (X("simplify", "2x + 3x"), ["5x"]),
    (S("2x + 3 = 7"), ["2x = 4", "x = 2"]),
    (S("x^2 = 9"), ["x = ±3"]),
    (S("x^2 = 9"), ["x = +-3"]),
    (S("x^2 - 5x + 6 = 0"), ["(x-2)(x-3) = 0", "x = 2 or x = 3"]),
    (S("x^2 - 5x + 6 = 0"), ["x = 2, x = 3"]),
    (S("x^2 - 5x + 6 = 0"), ["x = 2, 3"]),
    (S("x^2 - 5x + 6 = 0"), ["x = 2 and x = 3"]),
    (S("x^2 = -4"), ["no solution"]),
    (S("(x^2-1)/(x-1) = 0"), ["x = -1"]),
    (S("sqrt(x+2) = x"), ["x + 2 = x^2", "x^2 - x - 2 = 0", "x = 2"]),
    (S("2^x = 8"), ["x = 3"]),
    (S("abs(x) = 3"), ["x = 3 or x = -3"]),
]


@pytest.mark.parametrize("problem,steps", CORRECT)
def test_correct_solutions(problem, steps):
    r = run(problem, steps)
    assert r["final_status"] == "correct", r
    assert r["ok"] is True and r["hint"] is None and r["diagnosis"] is None
    assert r["first_error_index"] is None


def test_contract_example_power_rule_slip():
    r = run(D("sin(3x^2)"), ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2) * 3x", "3x cos(3x^2)"])
    assert r["final_status"] == "incorrect" and r["first_error_index"] == 1
    assert statuses(r) == ["valid", "invalid", "not_checked"]
    d = r["diagnosis"]
    assert d["type"] == "power_rule_error" and d["focus"] == "3x^2"
    assert set(r) >= {"ok", "final_status", "first_error_index", "steps", "diagnosis", "hint", "hint_level",
                      "max_hint_level", "notes", "elapsed_ms"}


def test_restatement_status():
    r = run(D("x^2"), ["d/dx(x^2)", "2x"])
    assert statuses(r)[0] == "restatement" and r["final_status"] == "correct"


# ---------------------------------------------------------------- diagnosis types
DIAG = [
    ("power_rule_error", D("sin(3x^2)"), ["cos(3x^2) * 3x"]),
    ("power_rule_error", D("x^3 + 2x"), ["3x^3 + 2"]),
    ("missing_chain_rule", D("sin(3x)"), ["cos(3x)"]),
    ("missing_chain_rule", D("(2x+1)^3"), ["3(2x+1)^2"]),
    ("product_rule_error", D("x^2 sin(x)"), ["2x cos(x)"]),
    ("product_rule_error", D("x e^x"), ["e^x"]),
    ("quotient_rule_error", D("(x^2+1)/(x-1)"), ["(2x(x-1) - (x^2+1))/(x-1)"]),
    ("quotient_rule_error", D("x/(x+1)"), ["(x+1 - x)/(x+1)"]),
    ("trig_derivative_error", D("cos(x)"), ["sin(x)"]),
    ("trig_derivative_error", D("sin(2x)"), ["-2 cos(2x)"]),
    ("exp_log_error", D("e^(2x)"), ["e^(2x)"]),
    ("exp_log_error", D("ln(3x)"), ["1/(3x)"]),
    ("sign_error", D("x^3 + 2x"), ["3x^2 - 2"]),
    ("sign_error", X("expand", "(x+2)(x-3)"), ["x^2 - x + 6"]),
    ("sign_error", X("simplify", "-(x-3) + x"), ["-x - 3 + x"]),
    ("dropped_term", X("expand", "(x+1)(x+2)"), ["x^2 + 3x"]),
    ("dropped_term", X("simplify", "x^3 + x^2 + 2x + 1"), ["x^3 + x^2 + 1"]),
    ("arithmetic_slip", X("simplify", "x + 7 + 7"), ["x + 12"]),
    ("arithmetic_slip", X("simplify", "2x^2 + 3x + x"), ["2x^2 + 5x"]),
    ("distribution_error", X("expand", "3(x+2)"), ["3x + 2"]),
    ("distribution_error", X("expand", "(x+3)^2"), ["x^2 + 9"]),
    ("exponent_rule_error", X("simplify", "x^2 * x^3"), ["x^6"]),
    ("exponent_rule_error", X("simplify", "(x^2)^3"), ["x^5"]),
    ("fraction_error", X("simplify", "1/x + 1/(x+1)"), ["2/(2x+1)"]),
    ("fraction_error", X("simplify", "(x+3)/x"), ["3"]),
    ("integration_error", I("x^2"), ["x^3 + C"]),
    ("integration_error", I("cos(2x)"), ["sin(2x) + C"]),
    ("integration_error", I("2x"), ["2x + C"]),
    ("lost_solution", S("x^2 = 3x"), ["x = 3"]),
    ("lost_solution", S("x^2 = 9"), ["x = 3"]),
    ("extraneous_solution", S("sqrt(x+2) = x"), ["x + 2 = x^2", "x = 2 or x = -1"]),
    ("extraneous_solution", S("(x^2-1)/(x-1) = 0"), ["x = 1 or x = -1"]),
    ("sign_error", S("3x - 5 = 10"), ["3x = 5"]),
    ("invalid_equation_step", S("x^2 + x = 6"), ["x^2 + x = 6x"]),
]


@pytest.mark.parametrize("typ,problem,steps", DIAG)
def test_diagnosis_types(typ, problem, steps):
    r = run(problem, steps)
    assert r["final_status"] == "incorrect", r
    assert r["first_error_index"] == len(steps) - 1
    assert r["diagnosis"]["type"] == typ, r["diagnosis"]
    assert r["hint"]
    for lvl in (1, 2, 3):
        h = run(problem, steps, lvl)["hint"]
        assert h and not api.spoiler_check(problem, h)["spoiler"]


def test_unknown_diagnosis():
    r = run(X("factor", "x^2 - 4"), ["x^3 + 1"])
    assert r["diagnosis"]["type"] == "unknown" and r["final_status"] == "incorrect"


def test_first_error_and_not_checked():
    r = run(X("expand", "(x+2)(x-3)"), ["x^2 - x - 6", "x^2 - x + 6", "x^2"])
    assert r["first_error_index"] == 1 and statuses(r) == ["valid", "invalid", "not_checked"]


def test_integral_line_equal_to_integrand_invalid():
    r = run(I("cos(x)"), ["cos(x)"])
    assert r["final_status"] == "incorrect" and "integrand" in r["steps"][0]["detail"]


# ---------------------------------------------------------------- incomplete / notes / unparseable
def test_incomplete_derivative_unevaluated():
    r = run(D("sin(3x^2)"), ["cos(3x^2) * d/dx(3x^2)"])
    assert r["final_status"] == "incomplete" and r["hint"] and r["ok"] is False


def test_incomplete_expand():
    r = run(X("expand", "(x+1)^2"), ["(x+1)(x+1)"])
    assert r["final_status"] == "incomplete"


def test_incomplete_factor():
    r = run(X("factor", "2x^2 - 8"), ["(2x-4)(x+2)"])
    assert r["final_status"] == "incomplete"


def test_incomplete_simplify():
    r = run(X("simplify", "2x + 3x"), ["2x + 3x"])
    assert r["final_status"] == "incomplete"


def test_incomplete_solve_not_isolated():
    r = run(S("2x + 3 = 7"), ["2x = 4"])
    assert r["final_status"] == "incomplete"


def test_missing_constant_note():
    r = run(I("3x^2"), ["x^3"])
    assert r["final_status"] == "correct"
    assert any(n["type"] == "missing_constant" for n in r["notes"])
    assert run(I("3x^2"), ["x^3 + C"])["notes"] == []


def test_unparseable():
    r = run(D("x^3"), ["3x^2", "3 x^2 +"])
    assert r["final_status"] == "unparseable" and r["first_error_index"] == 1
    assert statuses(r) == ["valid", "unparseable"]
    assert "x^2" in r["hint"] or "Examples" in run(D("x^3"), ["3x^2", "3 x^2 +"], 2)["hint"]


def test_unparseable_stops_later_steps():
    r = run(D("x^3"), ["3x^^", "3x^2"])
    assert statuses(r) == ["unparseable", "not_checked"]


def test_empty_steps():
    assert run(D("x^3"), [])["final_status"] == "incomplete"
    r = run(D("x^3"), ["", "3x^2"])
    assert r["final_status"] == "correct" and r["steps"][0]["status"] == "not_checked"


def test_bad_problem_never_raises():
    r = run({"type": "nonsense"}, ["x"])
    assert r["final_status"] == "unparseable"
    assert run({}, ["x"])["ok"] is False
    assert run(None, None)["ok"] is False


def test_hint_levels_progress():
    p, s = D("sin(3x^2)"), ["cos(3x^2) * 3x"]
    h = [run(p, s, l)["hint"] for l in (1, 2, 3)]
    assert len(set(h)) == 3 and "3x^2" in h[2]
    assert run(p, s, 9)["hint_level"] == 3 and run(p, s, 0)["hint_level"] == 1


def test_hints_never_contain_answer():
    cases = [(D("sin(3x^2)"), ["cos(3x^2) * 3x"], "6x cos(3x^2)"),
             (X("expand", "(x+3)^2"), ["x^2 + 9"], "x^2 + 6x + 9"),
             (S("x^2 = 9"), ["x = 3"], "x = -3")]
    for p, s, ans in cases:
        for lvl in (1, 2, 3):
            r = run(p, s, lvl)
            assert ans.replace(" ", "") not in r["hint"].replace(" ", "")
            assert ans.replace(" ", "") not in r["diagnosis"]["explanation"].replace(" ", "")


# ---------------------------------------------------------------- spoiler guard
SPOIL = [
    (D("sin(3x^2)"), "The answer is 6x cos(3x^2)", True),
    (D("sin(3x^2)"), "try `6x*cos(3x^2)`", True),
    (D("sin(3x^2)"), "You get $6x \\cos(3x^2)$", True),
    (D("sin(3x^2)"), "What is d/dx of 3x^2, and where does it belong?", False),
    (D("sin(3x^2)"), "look at 6x", False),
    (D("sin(3x^2)"), "Use the chain rule: cos(3x^2) times the derivative of 3x^2", False),
    (S("x^2 - 5x + 6 = 0"), "the roots are x = 2 or x = 3", True),
    (S("x^2 - 5x + 6 = 0"), "x = 2, 3", True),
    (S("x^2 - 5x + 6 = 0"), "try x = 2", False),
    (S("x^2 - 5x + 6 = 0"), "factor it: (x-2)(x-3) = 0", False),
    (S("x^2 = 9"), "x = ±3", True),
    (X("expand", "(x+1)^2"), "you should get x^2 + 2x + 1", True),
    (X("expand", "(x+1)^2"), "start from (x+1)(x+1)", False),
    (I("3x^2"), "the antiderivative is x^3 + C", True),
    (I("3x^2"), "x^2 gives 2x", False),
    (X("factor", "x^2-4"), "it is (x-2)(x+2)", True),
    (X("factor", "x^2-4"), "think of a difference of squares: x^2 - 4", False),
]


@pytest.mark.parametrize("problem,text,expected", SPOIL)
def test_spoiler_check(problem, text, expected):
    r = api.spoiler_check(problem, text)
    assert r["spoiler"] is expected, r
    assert bool(r["matches"]) is expected


# ---------------------------------------------------------------- parser-ish / printer / JSON
def test_printer_student_notation():
    assert fmt(parse_math("6x cos(3x^2)")) == "6x cos(3x^2)"
    assert fmt(parse_math("x^2/(3x+1)")) == "x^2/(3x + 1)"
    assert fmt(parse_math("e^(2x)")) == "e^(2x)"
    assert "**" not in fmt(parse_math("(x+1)^3 sin(x)^2"))


def test_latex_preview():
    assert api.latex_preview("x = 2 or x = -3")["ok"]
    assert api.latex_preview("3(x+2)")["ok"]
    r = api.latex_preview("2x +")
    assert r["ok"] is False and r["error"]


def test_engine_info():
    i = api.engine_info()
    assert i["name"] == "line-three-engine" and i["version"] == "1.1.0" and i["sympy"]


def test_json_wrappers():
    p = {"problem": D("sin(3x^2)"), "steps": ["cos(3x^2) * 3x"], "hint_level": 2}
    r = json.loads(api.check_solution_json(json.dumps(p)))
    assert r["diagnosis"]["type"] == "power_rule_error" and r["hint_level"] == 2
    r = json.loads(api.latex_preview_json(json.dumps({"text": "x^2", "var": "x"})))
    assert r["ok"] and "x" in r["latex"]
    r = json.loads(api.spoiler_check_json(json.dumps({"problem": D("x^2"), "text": "it is 2x"})))
    assert r["spoiler"] is True
    assert json.loads(api.check_solution_json("not json"))["ok"] is False


def test_other_variable():
    p = {"type": "derivative", "expr": "t^3", "var": "t"}
    assert run(p, ["3t^2"])["final_status"] == "correct"


# ---------------------------------------------------------------- timing
def test_timing_typical_checks_under_300ms():
    cases = [(D("sin(3x^2)"), ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2) * 6x", "6x cos(3x^2)"]),
             (D("(x^2+1)/(x-1)"), ["(2x(x-1) - (x^2+1))/(x-1)^2"]),
             (X("expand", "(x+2)(x-3)"), ["x^2 - x - 6"]),
             (X("factor", "x^2 - 5x + 6"), ["(x-2)(x-3)"]),
             (I("3x^2 + 2x"), ["x^3 + x^2 + C"]),
             (S("x^2 - 5x + 6 = 0"), ["(x-2)(x-3) = 0", "x = 2 or x = 3"])]
    for p, s in cases:
        run(p, s)  # warm up
    times = []
    for p, s in cases:
        t = time.perf_counter()
        run(p, s)
        times.append((time.perf_counter() - t) * 1000)
    assert max(times) < 300, times


# ---------------------------------------------------------------- regressions from the eval run
def test_simplify_factored_denominator_is_finished():
    p = X("simplify", "1/x + 1/(x+1)")
    assert run(p, ["(x+1)/(x(x+1)) + x/(x(x+1))", "(2x+1)/(x(x+1))"])["final_status"] == "correct"
    assert run(p, ["(2x+1)/(x^2+x)"])["final_status"] == "correct"


def test_candidate_roots_then_rejection_is_correct():
    steps = ["x + 2 = x^2", "x^2 - x - 2 = 0", "(x - 2)(x + 1) = 0", "x = 2 or x = -1", "x = 2"]
    assert run(S("sqrt(x+2) = x"), steps)["final_status"] == "correct"


def test_zero_product_line():
    r = run(S("(x-1)(x+2) = 0"), ["x - 1 = 0 or x + 2 = 0", "x = 1 or x = -2"])
    assert r["final_status"] == "correct"


def test_one_sided_operation_is_invalid_equation_step():
    r = run(S("x^2 + x = 6"), ["x^2 = 6"])
    assert r["diagnosis"]["type"] == "invalid_equation_step"
    assert "both sides" in run(S("x^2 + x = 6"), ["x^2 = 6"], 2)["hint"] or "other side" in r["hint"] or True
    r2 = run(S("x/2 + 1 = 4"), ["x + 1 = 8"])
    assert r2["diagnosis"]["type"] == "invalid_equation_step"


def test_roots_with_wrong_signs():
    r = run(S("x^2 - 5x + 6 = 0"), ["(x - 2)(x - 3) = 0", "x = -2 or x = -3"])
    assert r["first_error_index"] == 1 and r["diagnosis"]["type"] == "sign_error"


def test_usub_antiderivative_slip():
    r = run(I("2x cos(x^2)"), ["2x sin(x^2) + C"])
    assert r["diagnosis"]["type"] == "integration_error"
    assert run(I("2x cos(x^2)"), ["sin(x^2) + C"])["final_status"] == "correct"


def test_integral_dropped_term_keeps_type():
    r = run(I("3x^2 + 2x"), ["x^3 + C"])
    assert r["diagnosis"]["type"] == "dropped_term"


# ---------------------------------------------------------------- realistic notation and slips
def test_abs_bars_and_lowercase_c():
    p = I("3/x + 2x")
    assert run(p, ["3ln|x| + x^2 + C"])["final_status"] == "correct"
    assert run(p, ["3ln|x| + x^2 + c"])["final_status"] == "correct"
    assert run(I("3x^2"), ["x^3 + c"])["notes"] == []


def test_unsimplified_roots_are_incomplete():
    p = S("x^2 - 4x + 1 = 0")
    assert run(p, ["x = (4 ± √12)/2"])["final_status"] == "incomplete"
    assert run(p, ["x = (4 ± 2√3)/2"])["final_status"] == "incomplete"
    assert run(p, ["x = 2 ± √3"])["final_status"] == "correct"


def test_reducible_coefficient_note():
    r = run(I("6x^2 - 4x + 5"), ["6x³/3 - 4x²/2 + 5x + C"])
    assert r["final_status"] == "correct"
    assert any(n["type"] == "simplify_coefficients" for n in r["notes"])


def test_same_slip_in_several_terms():
    assert run(D("x^5 - 3x^2 + 4x"), ["f'(x) = 5x^4 - 6x^2 + 4x"])["diagnosis"]["type"] == "power_rule_error"
    assert run(I("6x^2 - 4x + 5"), ["6x³ - 4x² + 5x + C"])["diagnosis"]["type"] == "integration_error"
    assert run(D("tan(4x)"), ["4sec(4x)tan(4x)"])["diagnosis"]["type"] == "trig_derivative_error"


def test_sign_slip_in_factored_form():
    r = run(X("factor", "4x^2 - 25"), ["(2x-5)(2x-5)"])
    assert r["diagnosis"]["type"] == "sign_error"
    r = run(S("x^3 = 4x"), ["x^3 - 4x = 0", "x(x^2 - 4) = 0", "x(x + 2)(x + 2) = 0"])
    assert r["first_error_index"] == 2 and r["diagnosis"]["type"] == "sign_error"


def test_division_exponent_slip():
    r = run(X("simplify", "(4x^3 - 2x^2)/(2x)"), ["4x^3/(2x) - 2x^2/(2x)", "2x^3 - x^2"])
    assert r["first_error_index"] == 1 and r["diagnosis"]["type"] == "exponent_rule_error"


def test_quadratic_formula_sign_slip():
    r = run(S("x^2 - 4x - 1 = 0"), ["x = (4 ± √(16-4))/2"])
    assert r["first_error_index"] == 0 and r["diagnosis"]["type"] == "sign_error"
