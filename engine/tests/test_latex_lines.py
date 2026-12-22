"""Lines pasted as LaTeX, as a chat model writes them, are read like plain lines."""
import pytest

from line_three_engine.api import check_solution, latex_preview
from line_three_engine.parse import clean_line, latex_to_plain


def custom(kind, text):
    return {"id": "custom", "type": kind, "expr": None if kind == "solve" else text,
            "equation": text if kind == "solve" else None, "var": "x"}


@pytest.mark.parametrize("kind,expr,lines,status", [
    ("integral", "x", [r"\frac{x^2}{2} + C"], "correct"),
    ("integral", "x", [r"\dfrac{x^{2}}{2} + C"], "correct"),
    ("integral", "x", [r"$\frac{1}{2}x^2 + C$"], "correct"),
    ("integral", "x", [r"\frac{x^2}{3} + C"], "incorrect"),
    ("integral", "x e^x", [r"x e^x - \int e^x \, dx", r"x e^x - e^x + C"], "correct"),
    ("integral", "1/x", [r"\ln|x| + C"], "correct"),
    ("integral", "1/x", [r"\ln\left|x\right| + C"], "correct"),
    ("integral", "1/(x^2+1)", [r"\tan^{-1} x + C"], "correct"),
    ("integral", "1/(x^2+1)", [r"\tan^{-1}(x) + C"], "correct"),
    ("integral", "1/sqrt(1-x^2)", [r"\sin^{-1}(x) + C"], "correct"),
    ("integral", "1/sqrt(x^2+1)", [r"\sinh^{-1}(x) + C"], "correct"),
    ("integral", "-1/(x^2+1)", [r"\cot^{-1} x + C"], "correct"),
    ("derivative", "acos(x)", [r"-\frac{1}{\sqrt{1-x^2}}"], "correct"),
    ("integral", "1/(x^2+1)", [r"\tan^{-1} x^{2} + C"], "incorrect"),
    ("derivative", "x^3", [r"\frac{d}{dx}\left(x^3\right) = 3x^2"], "correct"),
    ("derivative", "x^3", [r"\frac{dy}{dx} = 3x^{2}"], "correct"),
    ("derivative", "x^2 sin(x)", [r"2x\sin x + x^2\cos x"], "correct"),
    ("derivative", "x^2 sin(x)", [r"2x \cdot \sin(x) + x^{2} \cdot \cos(x)"], "correct"),
    ("derivative", "x^2 sin(x)", [r"2x\cos x"], "incorrect"),
    ("derivative", "sqrt(x)", [r"\frac{1}{2\sqrt{x}}"], "correct"),
    ("derivative", "e^(3x)", [r"3e^{3x}"], "correct"),
    ("simplify", "x^(1/3) x^(2/3)", [r"\sqrt[3]{x} \cdot \sqrt[3]{x^2}", "x"], "correct"),
    ("solve", "x^2 = 4", [r"x = \pm 2"], "correct"),
    ("solve", "x^2 = 4", [r"x \in \{2, -2\}"], "correct"),
    ("solve", "x^2 = 4", [r"x \in {2, -2}"], "correct"),
    ("solve", "x^2 = 4", [r"$S = {-2, 2}$"], "correct"),
    ("solve", "x^2 = -4", [r"x \in \emptyset"], "correct"),
    ("solve", "x^2 - 5x + 6 = 0", [r"\left(x - 2\right)\left(x - 3\right) = 0", r"x = 2 \text{ or } x = 3"], "correct"),
])
def test_latex_lines_are_checked(kind, expr, lines, status):
    r = check_solution(custom(kind, expr), lines, 1)
    assert r["final_status"] == status, (lines, r["steps"])


@pytest.mark.parametrize("text", ["x^2 + 1", "2x sin(x)", "(x+1)^2", "x = 2 or x = -3", "∫ e^x dx", "x ∈ {2, -2}"])
def test_plain_lines_are_unchanged(text):
    assert latex_to_plain(text) == text


def test_unknown_command_is_still_unreadable():
    r = check_solution(custom("simplify", "x + x"), [r"\alpha + 1"], 1)
    assert r["final_status"] == "unparseable"


def test_preview_renders_pasted_latex():
    p = latex_preview(r"\frac{x^2}{2} + C", "x")
    assert p["ok"] is True and "frac" in p["latex"]


def test_clean_line_reads_latex_and_answer_words():
    assert clean_line(r"Answer: $\frac{x^2}{2} + C$.") == "((x^2)/(2)) + C"


def test_inverse_reciprocal_and_hyperbolic_names_are_not_powers():
    from line_three_engine.parse import latex_to_plain
    assert "arcsec" in latex_to_plain(r"\sec^{-1} x + C")
    assert "arccsc" in latex_to_plain(r"\csc^{-1}(x)")
    assert "asinh" in latex_to_plain(r"\sinh^{-1}(x) + C")
    assert "atanh" in latex_to_plain(r"\tanh^{-1} x")
