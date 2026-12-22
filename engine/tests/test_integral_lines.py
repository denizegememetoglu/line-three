"""Integration by parts written with an integral still to work out, and K or k as the constant."""
import pytest

from line_three_engine import api
from line_three_engine.parse import ParseError, parse_math, rewrite_integrals

I = lambda e: {"type": "integral", "expr": e, "var": "x"}
D = lambda e: {"type": "derivative", "expr": e, "var": "x"}


def run(problem, steps, level=1):
    return api.check_solution(problem, steps, level)


@pytest.mark.parametrize("expr, steps", [
    ("x e^x", ["x e^x - ∫e^x dx", "x e^x - e^x + C"]),
    ("x e^x", ["x e^x - ∫ e^x dx", "x e^x - e^x + C"]),
    ("x e^x", ["∫x e^x dx = x e^x - ∫e^x dx", "= x e^x - e^x + C"]),
    ("x e^x", ["x e^x - int e^x dx", "x e^x - e^x + C"]),
    ("x e^x", ["integral of x e^x dx = x e^x - integral of e^x dx", "x e^x - e^x + C"]),
    ("x e^x", ["x e^x - ∫(e^x)dx", "x e^x - e^x + C"]),
    ("x cos(x)", ["x sin(x) - ∫sin(x) dx", "x sin(x) + cos(x) + C"]),
    ("ln(x)", ["x ln(x) - ∫x * (1/x) dx", "x ln(x) - ∫1 dx", "x ln(x) - x + C"]),
    ("x^2 e^x", ["x^2 e^x - ∫2x e^x dx", "x^2 e^x - 2(x e^x - ∫e^x dx)", "x^2 e^x - 2x e^x + 2e^x + C"]),
])
def test_integration_by_parts_chains(expr, steps):
    r = run(I(expr), steps)
    assert r["final_status"] == "correct", r
    assert r["steps"][0]["latex"].count("\\int") >= 1


@pytest.mark.parametrize("expr, steps", [
    ("x e^x", ["x e^x - ∫e^x dx"]),
    ("x^2", ["∫x^2 dx"]),
])
def test_an_integral_left_in_the_last_line_is_not_finished(expr, steps):
    r = run(I(expr), steps)
    assert r["final_status"] == "incomplete"
    assert "integral" in r["hint"].lower()


def test_a_wrong_sign_after_integration_by_parts_is_found():
    r = run(I("x cos(x)"), ["x sin(x) - ∫sin(x) dx", "x sin(x) - cos(x) + C"])
    assert r["final_status"] == "incorrect"
    assert r["first_error_index"] == 1


def test_a_wrong_by_parts_line_is_found():
    r = run(I("x e^x"), ["x e^x + ∫e^x dx", "x e^x + e^x + C"])
    assert r["final_status"] == "incorrect"
    assert r["first_error_index"] == 0


@pytest.mark.parametrize("line, words", [
    ("x e^x - ∫e^x", "needs dx"),
    ("x e^x - ∫ dx", "nothing between"),
])
def test_unreadable_integrals_explain_what_is_missing(line, words):
    r = run(I("x e^x"), [line])
    assert r["final_status"] == "unparseable"
    assert words in r["steps"][0]["detail"]


@pytest.mark.parametrize("line, shown", [
    ("x^2 + K", "K"),
    ("x^2 + k", "k"),
    ("x^2 + 2K", "K"),
])
def test_k_names_the_constant(line, shown):
    r = run(I("2x"), [line])
    assert r["final_status"] == "correct", r
    assert r["notes"] == []
    assert shown in r["steps"][0]["latex"] and "C" not in r["steps"][0]["latex"]


def test_lowercase_c_still_names_the_constant():
    r = run(I("2x"), ["x^2 + c"])
    assert r["final_status"] == "correct"
    assert r["notes"] == []


def test_integrals_are_read_only_where_they_belong():
    # the spoiler guard and the other problem types parse without integrals
    with pytest.raises(ParseError):
        parse_math("x e^x - ∫e^x dx", "x")
    r = run(D("x^2"), ["∫2x dx"])
    assert r["final_status"] == "unparseable"
    # and a K outside an integral problem is still reported
    r = run(D("x^2"), ["2x + K"])
    assert r["final_status"] == "unparseable"


@pytest.mark.parametrize("text", ["sin(x) + 2", "x^2 - 3x", "Derivative((x^2), x)"])
def test_rewrite_leaves_lines_without_integrals_alone(text):
    assert rewrite_integrals(text, "x") == text


@pytest.mark.parametrize("text, part", [
    ("x e^x - ∫e^x dx", "\\int e^{x}"),
    ("∫x e^x dx = x e^x - ∫e^x dx", "\\int x e^{x}"),
    ("x e^x - int e^x dx", "\\int e^{x}"),
    ("x^2 + K", "K"),
])
def test_preview_reads_integrals_and_k(text, part):
    p = api.latex_preview(text, "x")
    assert p["ok"] is True and part in p["latex"], p


def test_preview_explains_a_missing_dx():
    p = api.latex_preview("x e^x - ∫e^x", "x")
    assert p["ok"] is False and "dx" in p["error"]
