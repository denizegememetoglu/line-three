"""Words and marks students type around the math: "Answer:", "so", "=>", a final period."""
import pytest

from line_three_engine import api
from line_three_engine.parse import clean_line

D = lambda e: {"type": "derivative", "expr": e, "var": "x"}
I = lambda e: {"type": "integral", "expr": e, "var": "x"}
S = lambda e: {"type": "solve", "equation": e, "var": "x"}


@pytest.mark.parametrize("raw, clean", [
    ("Answer: x = 2", "x = 2"),
    ("final answer: x = 2", "x = 2"),
    ("Ans: 6x cos(3x^2)", "6x cos(3x^2)"),
    ("Solution: x = 2 or x = 3", "x = 2 or x = 3"),
    ("so x = 2", "x = 2"),
    ("So, x = 2", "x = 2"),
    ("therefore x = 7", "x = 7"),
    ("Thus x = 7.", "x = 7"),
    ("then 2x = 4", "2x = 4"),
    ("=> x = 2", "x = 2"),
    ("⇒ x = 2", "x = 2"),
    ("∴ x = 2", "x = 2"),
    ("-> x = 2", "x = 2"),
    ("so => x = 2", "x = 2"),
    ("6x cos(3x^2).", "6x cos(3x^2)"),
    ("x = 0.5.", "x = 0.5"),
])
def test_clean_line_strips(raw, clean):
    assert clean_line(raw) == clean


@pytest.mark.parametrize("text", [
    "x = 2",
    "sin(x) + C",
    "sqrt(x) - 1",
    "-x + 3",
    "x = 0.5",
    "solution x = 2",   # no colon: left alone, the parser reports the word
    "Answer -x = 2",    # a minus after a label is never dropped
    "sox",
])
def test_clean_line_leaves_math_alone(text):
    assert clean_line(text) == text


@pytest.mark.parametrize("problem, steps", [
    (S("2x + 3 = 7"), ["2x = 4", "Answer: x = 2"]),
    (S("2x + 3 = 7"), ["2x = 4", "so x = 2."]),
    (S("x^2 - 5x + 6 = 0"), ["(x - 2)(x - 3) = 0", "=> x = 2 or x = 3"]),
    (D("sin(3x^2)"), ["cos(3x^2) * 6x", "therefore 6x cos(3x^2)."]),
    (D("x^3"), ["so f'(x) = 3x^2"]),
    (I("2x"), ["Answer: x^2 + C"]),
])
def test_wrapped_lines_are_checked(problem, steps):
    r = api.check_solution(problem, steps, 1)
    assert r["final_status"] == "correct", r


def test_wrapped_wrong_line_is_still_wrong():
    r = api.check_solution(S("x^2 - 5x + 6 = 0"), ["(x - 2)(x - 3) = 0", "Answer: x = 2"], 1)
    assert r["final_status"] == "incorrect"
    assert r["first_error_index"] == 1
    assert r["diagnosis"]["type"] == "lost_solution"


def test_input_is_reported_as_typed():
    r = api.check_solution(S("2x + 3 = 7"), ["Answer: x = 2"], 1)
    assert r["steps"][0]["input"] == "Answer: x = 2"


@pytest.mark.parametrize("text", ["Answer: x = 2", "so 6x cos(3x^2).", "=> x = 2 or x = 3"])
def test_preview_reads_wrapped_lines(text):
    assert api.latex_preview(text, "x")["ok"] is True
