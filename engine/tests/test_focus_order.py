"""The hint for a line with several unevaluated derivatives points at the first one as written.

It used to come from a set of atoms, so it changed from run to run with Python's hash seed."""
from line_three_engine.api import check_solution


def custom(expr):
    return {"id": "custom", "type": "derivative", "expr": expr, "equation": None, "var": "x"}


def test_first_derivative_in_reading_order():
    r = check_solution(custom("x^2 e^(3x)"), ["d/dx(x^2) e^(3x) + x^2 d/dx(e^(3x))"], 3)
    assert r["final_status"] == "incomplete"
    assert "d/dx(x^2)" in r["hint"]


def test_sum_rule_line_points_at_first_term():
    r = check_solution(custom("x^5 - 3x^2 + 4x"), ["d/dx(x^5) - 3 d/dx(x^2) + 4 d/dx(x)"], 3)
    assert r["final_status"] == "incomplete"
    assert "d/dx(x^5)" in r["hint"]
