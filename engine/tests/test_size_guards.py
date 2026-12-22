"""Inputs that used to run for minutes or hours: huge exact numbers, power towers, high powers.

Every check here must come back quickly with an answer or a readable message. In the browser a
hung check blocks the engine worker, so each test also asserts a time limit."""
import time

import pytest
import sympy as sp

from line_three_engine import numeric as nm
from line_three_engine.api import check_solution
from line_three_engine.parse import ParseError, parse_math

x = sp.Symbol("x")


def custom(kind, text):
    return {"id": "custom", "type": kind, "expr": None if kind == "solve" else text,
            "equation": text if kind == "solve" else None, "var": "x"}


def timed(fn, *args, limit=8.0):
    t0 = time.perf_counter()
    out = fn(*args)
    assert time.perf_counter() - t0 < limit, f"took longer than {limit} s"
    return out


@pytest.mark.parametrize("text", ["9^9^9", "10^10^10", "2^40000", "2^-50000", "1^(9^9^9)",
                                  "99999999!", "1001!", "(9^9)!", "(1/3)^9999", "(10!)!", "(7!)!", "((4!)!)!"])
@pytest.mark.parametrize("evaluate", [True, False])
def test_huge_numbers_are_refused_quickly(text, evaluate):
    t0 = time.perf_counter()
    with pytest.raises(ParseError, match="too big"):
        parse_math(text, evaluate=evaluate)
    assert time.perf_counter() - t0 < 1.0


@pytest.mark.parametrize("text", ["x^10001", "(x+1)^501", "((x+1)^30)^40", "(x^200)^60", "(2x)^(10^10)", "e^(10^10)", "x^(10!)"])
def test_too_high_powers_are_refused(text):
    with pytest.raises(ParseError, match="power is too high"):
        parse_math(text)


@pytest.mark.parametrize("text,value", [
    ("2^1000", sp.Integer(2) ** 1000),
    ("100!", sp.factorial(100)),
    ("5!", sp.Integer(120)),
    ("(3!)!", sp.Integer(720)),
    ("((3)!)!", sp.Integer(720)),
    ("(3! + 1)!", sp.Integer(5040)),
    ("(x!)!", sp.factorial(sp.factorial(x))),
    ("x^(3!)", x ** 6),
    ("(-1)^(10^9)", sp.Integer(1)),
    ("(x+1)^500", (x + 1) ** 500),
    ("x^1000", x ** 1000),
    ("(x^100)^100", x ** 10000),
    ("x^x^x^x", x ** (x ** (x ** x))),
    ("e^(x^2)", sp.exp(x ** 2)),
    ("x!", sp.factorial(x)),
    ("sqrt(x)^3", x ** sp.Rational(3, 2)),
])
def test_ordinary_powers_still_parse(text, value):
    assert parse_math(text) == value


def test_not_equal_sign_is_not_a_factorial():
    with pytest.raises(ParseError) as e:
        parse_math("2000 != 3")
    assert "too big" not in str(e.value)


def test_power_tower_numeric_check_returns():
    assert timed(nm.equal, x ** (x ** (x ** x)), x, "x", limit=5.0) is not True


def test_exact_points_for_high_powers():
    p = (x + 1) ** 50
    assert timed(nm.equal, sp.expand(p), p) is True
    assert timed(nm.equal, sp.expand(p) + 1, p) is False
    assert timed(nm.equal, 1000 * (x + 1) ** 999, (x + 1) ** 1000) is False


@pytest.mark.parametrize("kind,expr,line,status", [
    ("simplify", "x^x^x^x", "x", "incorrect"),
    ("derivative", "x^x^x^x", "x", "incorrect"),
    ("derivative", "(x+1)^500", "500(x+1)^499", "correct"),
    ("integral", "(x+1)^499", "(x+1)^500/500 + C", "correct"),
    ("integral", "x^2000", "x^2001/2001 + C", "correct"),
    ("integral", "x^2000", "x^2000 + C", "incorrect"),
    ("derivative", "x^1000", "1000x^999", "correct"),
    ("expand", "(x+1)^100", "x^100 + 1", "incorrect"),
    ("solve", "(x-1)^499 = 0", "x = 1", "correct"),
])
def test_heavy_custom_problems_finish(kind, expr, line, status):
    r = timed(check_solution, custom(kind, expr), [line], 1, limit=10.0)
    assert r["final_status"] == status


def test_huge_number_line_gets_a_readable_message():
    r = timed(check_solution, custom("simplify", "x + x"), ["9^9^9"], 1)
    assert r["final_status"] == "unparseable"
    assert "too big" in r["steps"][0]["detail"]


def test_huge_number_problem_is_refused():
    r = timed(check_solution, custom("simplify", "10^10^10"), ["1"], 1)
    assert r["ok"] is False or r["final_status"] == "unparseable"
