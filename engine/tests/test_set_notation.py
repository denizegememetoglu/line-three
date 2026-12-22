"""Solutions written as a set: {2, -2}, x ∈ {2, -2}, x in {2, -2}, S = {2, -2}."""
import pytest

from line_three_engine.api import check_solution, latex_preview
from line_three_engine.equations import set_notation


def solve(eq):
    return {"id": "custom", "type": "solve", "expr": None, "equation": eq, "var": "x"}


@pytest.mark.parametrize("line", ["x ∈ {2, -2}", "x in {2, -2}", "x \\in {2, -2}", "{-2, 2}", "{ -2 ; 2 }",
                                  "S = {2, -2}", "Solution set: {2, -2}", "solutions are {-2, 2}",
                                  "{x = 2, x = -2}", "x ∈ {±2}"])
def test_set_answers_are_read(line):
    r = check_solution(solve("x^2 = 4"), [line], 1)
    assert r["final_status"] == "correct", (line, r["steps"])


def test_a_set_missing_a_value_is_wrong():
    r = check_solution(solve("x^2 = 4"), ["x ∈ {2}"], 1)
    assert r["final_status"] == "incorrect"
    assert r["first_error_index"] == 0


@pytest.mark.parametrize("line", ["x ∈ {}", "{}", "x ∈ ∅"])
def test_empty_set_means_no_solution(line):
    assert check_solution(solve("x^2 = -4"), [line], 1)["final_status"] == "correct"


def test_set_after_working_lines():
    r = check_solution(solve("x^2 - 5x + 6 = 0"), ["(x - 2)(x - 3) = 0", "x ∈ {2, 3}"], 1)
    assert r["final_status"] == "correct"


@pytest.mark.parametrize("text", ["x = 2", "x^2 - 4 = 0", "2x + 1", "x = {2, -2}", "y ∈ {1}"])
def test_other_lines_are_left_alone(text):
    assert set_notation(text, "x") == text


def test_preview_reads_a_set():
    p = latex_preview("x ∈ {2, -2}", "x")
    assert p["ok"] is True
    assert "x = 2" in p["latex"] and "x = -2" in p["latex"]
