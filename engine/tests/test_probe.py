"""The number check must agree with the verdict and must never hand out an answer."""
import json
from pathlib import Path

import pytest

from line_three_engine import api

DATA = Path(__file__).resolve().parents[2] / "data"
BANK = {p["id"]: p for p in json.loads((DATA / "problems.json").read_text())}
DEMOS = json.loads((DATA / "demo_cases.json").read_text())


def test_wrong_equation_line_gets_a_value_that_only_satisfies_it():
    lines = ["2x - 6 = x + 4", "2x = x + 10", "3x = 10", "x = 10/3"]
    got = api.probe(BANK["eq-linear-02"], lines, 2)
    assert got == {"ok": True, "kind": "differ", "above_index": 1, "type": "root", "x": "10/3"}


def test_right_equation_line_gets_no_numbers():
    got = api.probe(BANK["eq-linear-02"], ["2x - 6 = x + 4", "2x = x + 10", "3x = 10"], 1)
    assert got == {"ok": True, "kind": "same", "above_index": 0, "type": "solutions"}


def test_a_true_solution_is_never_shown():
    got = api.probe(BANK["eq-quad-01"], ["(x - 2)(x - 3) = 0", "x = 2 or x = -3"], 1)
    assert got["x"] == "-3"


def test_lost_solution_shows_nothing():
    assert api.probe(BANK["eq-quad-02"], ["x^2 = 5x", "x = 5"], 1) == {"ok": False}


def test_wrong_expression_line_shows_two_values():
    got = api.probe(BANK["alg-expand-02"], ["x^2 + 9"], 0)
    assert got == {"ok": True, "kind": "differ", "above_index": None, "type": "value", "x": "2", "above": "25", "line": "13"}


def test_constant_answer_is_not_shown():
    problem = {"type": "simplify", "expr": "(2x + 2)/(x + 1)", "var": "x"}
    assert api.probe(problem, ["3"], 0) == {"ok": False}


def test_wrong_derivative_line_shows_nothing():
    lines = ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2) * 3x"]
    assert api.probe(BANK["deriv-chain-02"], lines, 1) == {"ok": False}
    same = api.probe(BANK["deriv-chain-02"], lines, 0)
    assert same["kind"] == "same" and same["x"] == "1.3" and same["above"] == same["line"]


def test_wrong_integral_compares_slope_with_integrand():
    got = api.probe(BANK["int-exp-01"], ["4e^(3x) + C"], 0)
    assert got["type"] == "slope" and got["kind"] == "differ" and got["above"] != got["line"]


@pytest.mark.parametrize("bad", [-1, 5])
def test_bad_index(bad):
    assert api.probe(BANK["eq-linear-01"], ["3x = 15"], bad) == {"ok": False}


@pytest.mark.parametrize("case", DEMOS, ids=[c["id"] for c in DEMOS])
def test_demo_cases_agree_with_the_verdict_and_do_not_leak(case):
    problem = BANK[case["problem_id"]]
    result = api.check_solution(problem, case["steps"])
    for i, step in enumerate(result["steps"]):
        got = api.probe(problem, case["steps"], i)
        if not got["ok"]:
            continue
        assert got["kind"] == ("differ" if step["status"] == "invalid" else "same")
        if problem["type"] == "derivative":
            assert got["kind"] == "same"
        if got["type"] == "root":
            truth = api.check_solution(problem, [f"x = {got['x']}"])
            assert truth["final_status"] != "correct"


def test_table_shows_the_broken_line():
    lines = ["3(x + 2) - 2(x - 1)", "3x + 6 - 2(x - 1)", "3x + 6 - 2x - 2", "x + 8"]
    got = api.value_table(BANK["alg-simplify-05"], lines)
    at = got["xs"].index(2)
    assert [row[at] for row in got["lines"]] == ["10", "10", "6", "10"]
    assert got["problem"][at] == "10" and got["same"] == [True, True, False, True]


def test_table_skips_points_where_a_wrong_line_agrees_or_nothing_is_defined():
    assert 0 not in api.value_table(BANK["alg-expand-02"], ["x^2 + 9"])["xs"]
    assert 3 not in api.value_table(BANK["alg-simplify-01"], ["x + 3"])["xs"]


@pytest.mark.parametrize("pid", ["deriv-chain-02", "int-exp-01", "eq-linear-02"])
def test_table_only_where_every_line_equals_the_problem(pid):
    assert api.value_table(BANK[pid], BANK[pid]["reference_steps"]) == {"ok": False}


def test_table_never_shows_a_constant_answer():
    assert api.value_table({"type": "simplify", "expr": "(2x + 2)/(x + 1)", "var": "x"}, ["3"]) == {"ok": False}


@pytest.mark.parametrize("case", DEMOS, ids=[c["id"] for c in DEMOS])
def test_table_agrees_with_the_first_wrong_line(case):
    got = api.value_table(BANK[case["problem_id"]], case["steps"])
    if got["ok"]:
        first = api.check_solution(BANK[case["problem_id"]], case["steps"])["first_error_index"]
        assert first == got["same"].index(False)


def test_table_links_and_gap_of_the_opening_example():
    got = api.value_table(BANK["alg-simplify-05"],
                          ["3(x + 2) - 2(x - 1)", "3x + 6 - 2(x - 1)", "3x + 6 - 2x - 2", "x + 8"])
    assert got["links"] == [True, False, False]
    assert got["gaps"] == [None, None, "4", None]


def test_table_gives_no_gap_when_it_changes_with_x():
    assert api.value_table(BANK["alg-expand-02"], ["x^2 + 9"])["gaps"] == [None]
