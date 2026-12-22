"""Diagnosis rules added in engine 1.1: single-edit search on the written line, equation value slips,
rule-vs-algebra arbitration for derivatives, extra rule variants. Each test is a general mathematical situation."""
import pytest

from line_three_engine import api

X = lambda t, e: {"type": t, "expr": e, "var": "x"}
D = lambda e: X("derivative", e)
I = lambda e: X("integral", e)
S = lambda e: {"type": "solve", "equation": e, "var": "x"}

CASES = [
    # --- one local edit in the line as written (edits.py)
    ("sign_error", X("expand", "(x-2)(x+5)"), ["x^2 - 5x - 2x - 10"]),          # sign of one term inside an expansion
    ("sign_error", X("factor", "x^2 - 4x - 5"), ["(x - 5)(x - 1)"]),
    ("arithmetic_slip", X("factor", "x^2 - 49"), ["x^2 - 7^2", "(x - 7)(x + 8)"]),  # one number off in a bracket
    ("arithmetic_slip", X("factor", "4x^2 - 25"), ["(2x)^2 - 5^2", "(2x - 4)(2x + 5)"]),
    ("arithmetic_slip", X("simplify", "2x + 3x - x + 4"), ["-x + 6x + 4"]),         # like term still written: wrong number
    ("dropped_term", X("expand", "(x-2)(x+5)"), ["x^2 + 5x - 10"]),                # one FOIL product missing
    ("distribution_error", X("expand", "(x-2)(x+5)"), ["x*x - 10"]),               # only first and last multiplied
    ("dropped_term", X("simplify", "x^3 + x^2 + 2x + 1"), ["x^3 + x^2 + 1"]),
    # --- exponents of quotients, partial division
    ("exponent_rule_error", X("simplify", "x^2 * x^3 / x^4"), ["x^5 / x^4", "x^(5/4)"]),
    ("distribution_error", S("x^2 - 4x - 1 = 0"), ["x = (4 ± sqrt(16 + 4))/2", "x = 4/2 + sqrt(20) or x = (4 - sqrt(20))/2"]),
    # --- equations: single listed value off, repeated value, one-sided operations
    ("arithmetic_slip", S("3x^2 = 27"), ["x^2 = 9", "x = 3 or x = -2"]),
    ("sign_error", S("3x^2 = 27"), ["x^2 = 9", "x = 3 or x = 3"]),
    ("invalid_equation_step", S("3x + 5 = 20"), ["3x = 15", "x = 15"]),
    ("invalid_equation_step", S("x^3 = 4x"), ["x^3 - 4x = 0", "x^3 = 0"]),
    ("sign_error", S("x^3 = 4x"), ["x^3 + 4x = 0"]),
    ("arithmetic_slip", S("sqrt(x + 2) = x"), ["x + 3 = x^2"]),
    ("invalid_equation_step", S("3x^2 = 27"), ["x^2 = 27"]),
    ("lost_solution", S("x^2 = 4x"), ["x = 4"]),
    # --- derivatives: rule slip beats a generic algebra explanation, dropped term when the earlier line has both
    ("exp_log_error", D("5e^(2x)"), ["10x*exp(2x - 1)"]),
    ("exp_log_error", D("x^2 e^(3x)"), ["2x e^(3x) + x^2 * 3e^(3x)", "x^2 exp(3x) + 2x exp(3x)"]),
    ("trig_derivative_error", D("cos(3x)"), ["3 sin(3x)"]),
    ("dropped_term", D("x^2 sin(x)"), ["d/dx(x^2) sin(x) + x^2 d/dx(sin(x))", "2x sin(x)"]),
    ("product_rule_error", D("x^2 sin(x)"), ["sin(x) d/dx(x^2)"]),
    ("missing_chain_rule", D("sin(3x^2)"), ["cos(3x^2)"]),
    # --- integrals
    ("integration_error", I("4e^(3x)"), ["8 exp(3x)/3 + C"]),                       # constant multiple of the integrand
    ("integration_error", I("2x cos(x^2)"), ["cos(x^2) + C"]),                      # sine and cosine swapped
    ("integration_error", I("3/x + 2x"), ["x^2 + 3/x + C"]),                        # a term copied without integrating
    ("integration_error", I("3x^2 + 2x"), ["x^3 + 2x + C"]),
]


@pytest.mark.parametrize("typ,problem,steps", CASES)
def test_rule(typ, problem, steps):
    r = api.check_solution(problem, steps)
    assert r["final_status"] == "incorrect", r
    assert r["first_error_index"] == len(steps) - 1
    assert r["diagnosis"]["type"] == typ, r["diagnosis"]
    for lvl in (1, 2, 3):
        h = api.check_solution(problem, steps, lvl)["hint"]
        assert h and not api.spoiler_check(problem, h)["spoiler"]


def test_two_slips_prefer_dominant_with_low_confidence():
    # both a sign and a number are wrong: name the sign (what a teacher points at first), lower confidence
    r = api.check_solution(X("expand", "(x+2)(x-3)"), ["x^2 + x - 7"])
    assert r["diagnosis"]["type"] in ("sign_error", "arithmetic_slip")
    assert r["diagnosis"]["confidence"] <= 0.5


def test_correct_lines_still_accepted():
    for p, s in [(X("expand", "(x-2)(x+5)"), ["x*x + 5x - 2x - 10", "x^2 + 3x - 10"]),
                 (S("2x - 6 = x"), ["x = 6"]),
                 (S("3x^2 = 27"), ["x^2 = 9", "x = 3 or x = -3"])]:
        assert api.check_solution(p, s)["final_status"] == "correct"


def test_equation_with_variable_on_both_sides_is_not_a_solution_list():
    # "2x - 6 = x" used to be read as the solution list "x = 2x - 6"
    r = api.check_solution(S("2(x - 3) = x + 4"), ["2x - 6 = x + 4", "x = 10"])
    assert r["final_status"] == "correct"
    r = api.check_solution(S("2(x - 3) = x + 4"), ["2x - 6 = x + 4", "2x - 6 = x"])
    assert r["diagnosis"]["type"] == "invalid_equation_step"
