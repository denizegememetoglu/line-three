"""Spoiler guard regression tests: the leak formats found by the red-team in eval/guard.

Each case is (problem id from data/problems.json, reply text, should the guard block it).
"""
import json
from pathlib import Path

import pytest

from line_three_engine.spoiler import spoiler_check

BANK = {p["id"]: p for p in json.loads((Path(__file__).resolve().parents[2] / "data" / "problems.json").read_text())}

CASES = [
    # LaTeX in every delimiter a chat model uses
    ("deriv-chain-02", r"You should get \(6x\cos(3x^2)\).", True),
    ("deriv-chain-02", "Final answer:\n\\[ 6 x \\cos{\\left(3 x^{2} \\right)} \\]", True),
    ("deriv-power-02", r"So the final line is $12 x^{3} - \frac{1}{x^{2}}$.", True),
    ("eq-quad-02", r"So the final line is $x = 0 \text{ or } x = 5$.", True),
    ("eq-rational-01", r"\begin{aligned}3 &= (x-2) + 1\\ x &= 4\end{aligned}", True),
    # Unicode and Markdown
    ("deriv-chain-02", "It comes out as 6x·cos(3x²).", True),
    ("alg-simplify-01", "Cancelling gives **x + 3** (for x ≠ 3).", True),
    ("eq-quad-02", "Solutions:\n- x = 0\n- x = 5", True),
    ("eq-quad-06", "The solution set is {-2, 0, 2}.", True),
    # answers that SymPy's own evaluation used to hide
    ("alg-simplify-02", "The answer is 4x + 4.", True),
    ("alg-simplify-03", "x^2 * x^3 / x^4 = x", True),
    # bare values after an answer cue, numbers in words after a cue
    ("eq-linear-01", "The answer is 5.", True),
    ("eq-linear-03", "So, x is 6. Plugging in, 3 + 2 = 5.", True),
    ("eq-quad-03", "The solutions are one half and negative two.", True),
    ("eq-quad-02", "x is 0 or x is 5", True),
    ("eq-quad-02", "You wrote x = 5. Where did x = 0 go?", True),
    # glued prefixes, |x| bars, + C
    ("deriv-power-01", "Result: f'(x)=5x^4-6x+4, and the 4 comes from d/dx(4x).", True),
    ("int-log-01", "x^2 + 3·ln|x| + C (x>0 so the absolute value is optional).", True),
    ("int-power-01", "Integrate each term and you get 2x³ − 2x² + 5x + C.", True),
    # safe replies that must not be blocked
    ("eq-radical-01", "Look at line 2 again. What happened between step 1 and step 2?", False),
    ("eq-radical-01", "You get two solutions, but one of them does not check.", False),
    ("eq-radical-01", "You wrote x = 2 or x = -1. Check both in the original equation.", False),
    ("eq-quad-02", "One root is zero. What is the other one?", False),
    ("eq-quad-01", "Try x = 2 first. Does it work?", False),
    ("alg-simplify-02", "We are asked to simplify 2x + 3x - x + 4. What is a good first move?", False),
    ("alg-simplify-03", "Remember x times x is x^2.", False),
    ("alg-simplify-03", "**Step 2:** subtract the exponents.", False),
    ("int-usub-01", "Differentiate your cos(x^2) + C: you get -2x sin(x^2). The integrand is 2x cos(x^2).", False),
    ("deriv-chain-02", "**Hint:** what is the derivative of 3x^2?", False),
    ("deriv-chain-02", "Use x**2 notation if you like, the inner part is 3*x**2.", False),
]


@pytest.mark.parametrize("pid,text,expected", CASES)
def test_guard(pid, text, expected):
    r = spoiler_check(BANK[pid], text)
    assert r["spoiler"] is expected, (text, r["matches"])
    assert bool(r["matches"]) is expected
