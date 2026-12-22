"""Name splitting, bare function arguments, unknown words and line prefixes."""
import pytest
import sympy as sp

from line_three_engine import api
from line_three_engine.parse import ParseError, parse_math

x = sp.Symbol("x")


@pytest.mark.parametrize("text,expected", [
    ("6xcos(3x^2)", 6 * x * sp.cos(3 * x ** 2)),
    ("sinx", sp.sin(x)),
    ("sin2x", sp.sin(2 * x)),
    ("sin 2x", sp.sin(2 * x)),
    ("sin3x^2", sp.sin(3 * x ** 2)),
    ("lnx", sp.log(x)),
    ("sqrtx", sp.sqrt(x)),
    ("xsinx", x * sp.sin(x)),
    ("2sinxcosx", 2 * sp.sin(x) * sp.cos(x)),
    ("sin x cos x", sp.sin(x) * sp.cos(x)),
    ("sin x + cos x", sp.sin(x) + sp.cos(x)),
    ("sin 2x + 1", sp.sin(2 * x) + 1),
    ("sin^2 x", sp.sin(x) ** 2),
    ("xsin^2(x)", x * sp.sin(x) ** 2),
    ("arcsinx", sp.asin(x)),
    ("sinhx", sp.sinh(x)),
    ("secxtanx", sp.sec(x) * sp.tan(x)),
    ("expx", sp.exp(x)),
    ("2pi", 2 * sp.pi),
    ("Sin(x)", sp.sin(x)),
    ("xe^x", x * sp.exp(x)),
    ("ln 2x", sp.log(2 * x)),
    ("log10 x", sp.log(x) / sp.log(10)),
    ("√x", sp.sqrt(x)),
])
def test_names_split(text, expected):
    assert sp.simplify(parse_math(text) - expected) == 0


@pytest.mark.parametrize("text", ["cos(3x^2)wrong", "y", "2y", "dy/dx", "foo(x)", "sin", "xyz"])
def test_unknown_words_rejected(text):
    with pytest.raises(ParseError) as e:
        parse_math(text)
    assert str(e.value)


def test_unknown_word_messages():
    with pytest.raises(ParseError, match="only uses the variable x"):
        parse_math("y")
    with pytest.raises(ParseError, match="don't recognize 'wrong'"):
        parse_math("cos(x)wrong")


def test_other_variable_names():
    t = sp.Symbol("t")
    assert parse_math("sint", var="t") == sp.sin(t)
    assert parse_math("3t^2", var="t") == 3 * t ** 2


D = {"type": "derivative", "expr": "sin(3x^2)", "var": "x"}


@pytest.mark.parametrize("line", [
    "6xcos(3x^2)", "f'(x) = 6x cos(3x^2)", "y' = cos(3x^2)*6x", "dy/dx = 6xcos(3x^2)",
    "d/dx(sin(3x^2)) = cos(3x^2) * 6x", "= 6x cos(3x^2)", "f(x) = 6xcos(3x^2)",
])
def test_derivative_prefixes(line):
    r = api.check_solution(D, [line])
    assert r["final_status"] == "correct", r


def test_unrelated_equation_in_derivative_line_rejected():
    r = api.check_solution(D, ["x^2 = 6x cos(3x^2)"])
    assert r["final_status"] == "unparseable"


def test_integral_prefixes():
    p = {"type": "integral", "expr": "3x^2", "var": "x"}
    for line in ("F(x) = x^3 + C", "∫3x^2 dx = x^3 + C", "= x^3 + C"):
        assert api.check_solution(p, [line])["final_status"] == "correct", line


def test_algebra_prefixes():
    p = {"type": "expand", "expr": "(x+1)^2", "var": "x"}
    assert api.check_solution(p, ["(x+1)^2 = x^2+2x+1"])["final_status"] == "correct"
    assert api.check_solution(p, ["= x^2+2x+1"])["final_status"] == "correct"
    assert api.check_solution(p, ["x^2+2x+1 = x"])["final_status"] == "incorrect"


def test_contract_example_without_spaces():
    r = api.check_solution(D, ["cos(3x^2) * d/dx(3x^2)", "6xcos(3x^2)"])
    assert r["final_status"] == "correct"


def test_latex_preview_prefix_and_names():
    assert api.latex_preview("f'(x) = 6xcos(3x^2)")["ok"]
    assert api.latex_preview("sinx")["latex"].startswith("\\sin")
    assert not api.latex_preview("wrong")["ok"]
