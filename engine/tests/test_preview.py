"""latex_preview keeps the typed order, shares the parser rules, and errors are friendly sentences."""
import pytest

from line_three_engine import api


def test_preview_keeps_input_order():
    assert api.latex_preview("3 + x^2")["latex"] == "3 + x^{2}"
    assert api.latex_preview("-x + 2x + 3x")["latex"] == "- x + 2 x + 3 x"
    assert api.latex_preview("1/2 + x")["latex"] == r"\frac{1}{2} + x"


def test_preview_unknown_word_and_sinx():
    r = api.latex_preview("wrong")
    assert not r["ok"] and r["error"] == "I don't recognize 'wrong'. Use x as the variable."
    r = api.latex_preview("sinx")
    assert r["ok"] and r["latex"] == r"\sin{\left(x \right)}"


def test_bad_problem_expression_is_rejected():
    r = api.check_solution({"type": "simplify", "expr": "wrong"}, ["x"])
    assert r["final_status"] == "unparseable"
    assert r["notes"][0]["type"] == "bad_problem"


@pytest.mark.parametrize("text", ["(x+1", "x^", "2x +", "x +* 2", "x = = 2", "sin", "", "3 $ 4", "wrong", "y + 1"])
def test_error_messages_are_friendly(text):
    r = api.latex_preview(text)
    if r["ok"]:
        return
    e = r["error"]
    assert e[0].isupper() and e.endswith(".") and len(e) < 160, e


def test_check_error_details_are_friendly():
    r = api.check_solution({"type": "expand", "expr": "(x+1)^2"}, ["(x+1", "x^2"])
    d = r["steps"][0]["detail"]
    assert d[0].isupper() and d.endswith(".")


@pytest.mark.parametrize("typed,ascii_", [
    ("x²", "x^2"), ("x²³", "x^(23)"), ("x⁻¹", "x^(-1)"), ("x³+2x²−1", "x^3+2x^2-1"),
    ("√(x)", "sqrt(x)"), ("√5", "sqrt(5)"), ("√x + 1", "sqrt(x) + 1"), ("2·x", "2*x"), ("3×x", "3*x"),
    ("3⋅x", "3*x"), ("x÷2", "x/2"), ("−x", "-x"), ("x – 2", "x - 2"), ("π", "pi"),
])
def test_unicode_math_is_normalised(typed, ascii_):
    from line_three_engine.parse import normalize
    assert normalize(typed) == ascii_


def test_unicode_input_checks_like_ascii():
    p = {"type": "derivative", "expr": "x^3", "var": "x"}
    assert api.check_solution(p, ["3x²"])["final_status"] == "correct"
    assert api.check_solution(p, ["3·x^2"])["final_status"] == "correct"
    r = api.check_solution({"type": "simplify", "expr": "x^2 * x^3", "var": "x"}, ["x⁵"])
    assert r["final_status"] == "correct"
    assert api.latex_preview("√5 + x²")["ok"]
