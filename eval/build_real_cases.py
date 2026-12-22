"""Build eval/real_cases.jsonl: hand-written, realistic student attempts.

Every steps list below is authored by hand (no mutation code). Each case is
verified with SymPy through mlib (independent of the engine's checker) and the
jsonl is written only when all cases pass.

Run: eval/.venv/bin/python eval/build_real_cases.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mlib  # noqa: E402

ROOT = HERE.parent
OUT = HERE / "real_cases.jsonl"
TYPES = [
    "sign_error", "arithmetic_slip", "distribution_error", "exponent_rule_error",
    "fraction_error", "dropped_term", "power_rule_error", "missing_chain_rule",
    "product_rule_error", "quotient_rule_error", "trig_derivative_error",
    "exp_log_error", "integration_error", "invalid_equation_step",
    "lost_solution", "extraneous_solution",
]

CASES: list[dict] = []


def E(pid, steps, idx, typ, note):
    CASES.append(dict(problem_id=pid, kind="error", steps=steps, idx=idx, type=typ, note=note))


def C(pid, steps, note):
    CASES.append(dict(problem_id=pid, kind="correct", steps=steps, idx=None, type=None, note=note))


def I(pid, steps, note):
    CASES.append(dict(problem_id=pid, kind="incomplete", steps=steps, idx=None, type=None, note=note))


# ======================================================================
# algebra: simplify
# ======================================================================
P = "alg-simplify-01"
E(P, ["x^2/x - 9/3", "x - 3"], 0, "fraction_error", "cancelled numerator and denominator term by term")
E(P, ["(x-3)(x+3)/(x-3)", "x-3"], 1, "sign_error", "factored correctly then kept the wrong factor")
C(P, ["(x^2-9)/(x-3)", "(x+3)(x-3)/(x-3)", "x+3"], "restated problem, factored, cancelled")

P = "alg-simplify-02"
E(P, ["6x - x + 4", "5x + 4"], 0, "arithmetic_slip", "added 2x and 3x as 6x")
E(P, ["5x - x", "4x"], 0, "dropped_term", "forgot the +4")
E(P, ["5x - x + 4", "4x - 4"], 1, "sign_error", "turned +4 into -4 when combining")

P = "alg-simplify-03"
E(P, ["x^6/x^4", "x^2"], 0, "exponent_rule_error", "multiplied exponents instead of adding")
E(P, ["x^5/x^4", "x^(5/4)"], 1, "exponent_rule_error", "divided exponents instead of subtracting")
C(P, ["x^(2+3-4)", "x^1", "x"], "combined exponents in one line")

P = "alg-simplify-04"
E(P, ["(1+1)/(x+x+1)", "2/(2x+1)"], 0, "fraction_error", "added numerators and denominators")
E(P, ["(x+1)/(x(x+1)) + x/(x(x+1))", "(x+1+x)/(x^2 (x+1)^2)"], 1, "fraction_error", "multiplied the common denominator again")
C(P, ["(1*(x+1) + 1*x)/(x(x+1))", "(2x+1)/(x(x+1))"], "explicit multiplication by 1")

P = "alg-simplify-05"
E(P, ["3x + 2 - 2x + 2", "x + 4"], 0, "distribution_error", "did not multiply the 2 by 3")
E(P, ["3x + 6 - 2x - 2", "x + 4"], 0, "sign_error", "kept the minus on 2 times -1")
C(P, ["3x + 6 - (2x - 2)", "x + 8"], "kept the bracket for the subtraction")

P = "alg-simplify-06"
E(P, ["4x^3/(2x) - 2x^2", "2x^2 - 2x^2", "0"], 0, "fraction_error", "divided only the first term by 2x")
E(P, ["4x^3/(2x) - 2x^2/(2x)", "2x^3 - x^2"], 1, "exponent_rule_error", "did not lower the exponent when cancelling x")

# ======================================================================
# algebra: expand
# ======================================================================
P = "alg-expand-01"
E(P, ["3(x^2 + x - 2)", "3x^2 + x - 2"], 1, "distribution_error", "multiplied only the first term by 3")
E(P, ["(3x + 6)(x - 1)", "3x^2 - 3x + 6x + 6", "3x^2 + 3x + 6"], 1, "sign_error", "6 times -1 written as +6")
I(P, ["(3x + 6)(x - 1)"], "pulled the 3 in but stopped before multiplying out")
C(P, ["(3x+6)(x-1)", "3x^2 - 3x + 6x - 6", "3x^2 + 3x - 6"], "multiplied the 3 into the first bracket")

P = "alg-expand-02"
E(P, ["x^2 + 9"], 0, "distribution_error", "squared each term of the bracket")
E(P, ["x^2 + 3x + 3x + 9", "x^2 + 5x + 9"], 1, "arithmetic_slip", "3x + 3x written as 5x")
C(P, ["x^2 + 2*3*x + 3^2"], "used the binomial square formula directly")

P = "alg-expand-03"
E(P, ["x^2 + 5x - 2x + 10", "x^2 + 3x + 10"], 0, "sign_error", "-2 times 5 written as +10")
E(P, ["x^2 + 5x - 2x", "x^2 + 3x"], 0, "dropped_term", "forgot the last product")
C(P, ["x**2 + 5*x - 2*x - 10", "x**2 + 3*x - 10"], "FOIL with ** notation")

P = "alg-expand-04"
E(P, ["2x*x^2 - 2x*3x + 2x*4", "2x^2 - 6x^2 + 8x"], 1, "exponent_rule_error", "x times x^2 turned into x^2")
E(P, ["2x^3 - 3x + 4"], 0, "distribution_error", "multiplied 2x into the first term only")

P = "alg-expand-05"
E(P, ["2x^3 + 2x^2 + 6x - x^2 + x + 3", "2x^3 + x^2 + 7x + 3"], 0, "sign_error", "-1 times x and 3 lost the minus")
E(P, ["2x^3 + 2x^2 + 6x - x^2 - x - 3", "2x^3 + 3x^2 + 5x - 3"], 1, "arithmetic_slip", "2x^2 - x^2 written as 3x^2")
C(P, ["2x(x^2 + x + 3) - (x^2 + x + 3)", "2x^3 + 2x^2 + 6x - x^2 - x - 3", "2x^3 + x^2 + 5x - 3"], "split 2x - 1 first")

# ======================================================================
# algebra: factor
# ======================================================================
P = "alg-factor-01"
E(P, ["(x - 7)(x - 7)"], 0, "sign_error", "both factors with minus")
E(P, ["(x - 9)(x + 9)"], 0, "arithmetic_slip", "square root of 49 taken as 9")

P = "alg-factor-02"
E(P, ["(4x - 5)(4x + 5)"], 0, "arithmetic_slip", "square root of 4x^2 taken as 4x")
E(P, ["(2x - 5)(2x - 5)"], 0, "sign_error", "both factors with minus")
C(P, ["(2x)^2 - 5^2", "(2x - 5)(2x + 5)"], "wrote both as squares first")
I(P, ["(2x)^2 - 5^2"], "rewrote as squares but did not factor")

P = "alg-factor-03"
E(P, ["(x + 2)(x + 6)"], 0, "arithmetic_slip", "product 12 right but sum 8")
E(P, ["(x - 3)(x - 4)"], 0, "sign_error", "negative numbers for a positive middle term")
I(P, ["x^2 + 3x + 4x + 12", "x(x + 3) + 4(x + 3)"], "grouped but did not pull out the common bracket")

P = "alg-factor-04"
E(P, ["(2x - 1)(x + 3)"], 0, "sign_error", "signs swapped between the factors")
E(P, ["2x^2 - 6x + x - 3", "2x(x - 3) + (x - 3)", "(2x + 1)(x + 3)"], 2, "sign_error", "common bracket written with the wrong sign")
C(P, ["(2x + 1)(x - 3)"], "factored in one go")

P = "alg-factor-05"
E(P, ["3(x^2 - 4x + 3)", "3(x + 1)(x + 3)"], 1, "sign_error", "roots written with the wrong signs")
E(P, ["3(x - 1)(x - 4)"], 0, "arithmetic_slip", "pair with product 4 instead of 3")
E(P, ["3(x^2 - 4x)"], 0, "dropped_term", "forgot the +3 inside the bracket")
I(P, ["3(x^2 - 4x + 3)"], "pulled out 3 only")

P = "alg-factor-06"
E(P, ["x^2(x + 2) + 3(x + 2)", "(x^2 + 3)(x - 2)"], 1, "sign_error", "common bracket sign flipped")
E(P, ["x^2(x + 2) + 3(x + 2)", "(x^2 + 3)"], 1, "dropped_term", "forgot the common bracket")
C(P, ["(x + 2)(x^2 + 3)"], "factored by inspection")

# ======================================================================
# equations: linear
# ======================================================================
P = "eq-linear-01"
E(P, ["3x + 5 = 20", "3x = 20 + 5", "x = 25/3"], 1, "sign_error", "moved +5 across without changing the sign")
E(P, ["3x + 5 = 20", "3x = 20", "x = 20/3"], 1, "invalid_equation_step", "subtracted 5 from the left side only")
C(P, ["3x + 5 - 5 = 20 - 5", "3x = 15", "x = 15/3", "x = 5"], "subtracted 5 on both sides visibly")

P = "eq-linear-02"
E(P, ["2x - 3 = x + 4", "x - 3 = 4", "x = 7"], 0, "distribution_error", "2(x-3) expanded to 2x - 3")
E(P, ["2x - 6 = x + 4", "x = 4 - 6", "x = -2"], 1, "sign_error", "moved -6 with the wrong sign")
C(P, ["2(x - 3) = x + 4", "2x - 6 = x + 4", "x - 6 = 4", "x = 10"], "restated problem then standard route")

P = "eq-linear-03"
E(P, ["2x/5 = 5", "2x = 25", "x = 25/2"], 0, "fraction_error", "added fractions by adding denominators")
E(P, ["3x/6 + 2x/6 = 5", "5x/6 = 5", "5x = 5", "x = 1"], 2, "invalid_equation_step", "multiplied by 6 on the left side only")
I(P, ["3x/6 + 2x/6 = 5", "5x/6 = 5"], "common denominator, not solved yet")

P = "eq-linear-04"
E(P, ["2(2x - 1) = 3x + 1", "4x - 2 = 3x + 1", "x = 3"], 0, "distribution_error", "forgot to multiply the 1 by 6")
E(P, ["2(2x - 1) = 3x + 6", "4x - 2 = 3x + 6", "x = 6 - 2"], 2, "sign_error", "moved -2 with the wrong sign")
E(P, ["2x - 1 = x/2 + 1", "4x - 2 = x + 2", "3x = 4", "x = 4/3"], 0, "invalid_equation_step", "cleared the denominator on one side only")
I(P, ["2(2x - 1) = 3x + 6", "4x - 2 = 3x + 6", "x - 2 = 6"], "collected x terms but stopped")
C(P, ["4x - 2 = 3x + 6", "x = 8"], "jumped straight to the cleared equation")

# ======================================================================
# equations: quadratic
# ======================================================================
P = "eq-quad-01"
E(P, ["(x + 2)(x + 3) = 0", "x = -2 or x = -3"], 0, "sign_error", "wrong signs in the factors")
E(P, ["(x - 2)(x - 3) = 0", "x = -2 or x = -3"], 1, "sign_error", "read the roots with the wrong sign")
E(P, ["(x - 2)(x - 3) = 0", "x = 2"], 1, "lost_solution", "only used one factor")
E(P, ["x = (5 ± sqrt(25 - 24))/2", "x = (5 ± 1)/2", "x = 3 or x = 1"], 2, "arithmetic_slip", "(5 - 1)/2 written as 1")
C(P, ["x - 2 = 0 or x - 3 = 0", "x = 2 or x = 3"], "skipped the factored form")

P = "eq-quad-02"
E(P, ["x^2 = 5x", "x = 5"], 1, "lost_solution", "divided both sides by x")
E(P, ["x^2/x = 5x/x", "x = 5"], 0, "lost_solution", "divided by x written out")
E(P, ["x^2 + 5x = 0", "x(x + 5) = 0", "x = 0 or x = -5"], 0, "sign_error", "moved 5x with the wrong sign")
I(P, ["x^2 - 5x = 0", "x(x - 5) = 0"], "factored but did not read off the roots")

P = "eq-quad-03"
E(P, ["(2x + 1)(x - 2) = 0", "x = -1/2 or x = 2"], 0, "sign_error", "signs of the factors swapped")
E(P, ["x = (-3 ± sqrt(9 + 16))/4", "x = (-3 ± 5)/4", "x = 2/4 or x = -2/4"], 2, "arithmetic_slip", "-3 - 5 written as -2")
E(P, ["(2x - 1)(x + 2) = 0", "x = 1/2"], 1, "lost_solution", "only solved the first factor")
E(P, ["(2x - 1)(x + 2) = 0", "x = 2 or x = -2"], 1, "fraction_error", "2x - 1 = 0 solved as x = 2")

P = "eq-quad-04"
E(P, ["x = (4 ± sqrt(16 - 4))/2", "x = (4 ± sqrt(12))/2", "x = 2 ± sqrt(3)"], 0, "sign_error", "forgot -4ac is +4 here")
E(P, ["x = (4 ± sqrt(16 + 4))/2", "x = (4 ± sqrt(20))/2", "x = 2 ± sqrt(10)"], 2, "arithmetic_slip", "sqrt(20)/2 written as sqrt(10)")
E(P, ["x = (-4 ± sqrt(20))/2", "x = -2 ± sqrt(5)"], 0, "sign_error", "used b instead of -b")
C(P, ["x = (4 ± sqrt(20))/2", "x = (4 ± 2 sqrt(5))/2", "x = 2 ± sqrt(5)"], "simplified the radical")

P = "eq-quad-05"
E(P, ["x^2 = 9", "x = 3"], 1, "lost_solution", "forgot the negative root")
E(P, ["3x^2 = 27", "x^2 = 24", "x = ±sqrt(24)"], 1, "invalid_equation_step", "subtracted 3 instead of dividing")
E(P, ["x^2 = 6", "x = ±sqrt(6)"], 0, "arithmetic_slip", "27 divided by 3 written as 6")
I(P, ["x^2 = 9"], "divided by 3 and stopped")

P = "eq-quad-06"
E(P, ["x^2 = 4", "x = 2 or x = -2"], 0, "lost_solution", "divided both sides by x")
E(P, ["x^3 - 4x = 0", "x(x^2 - 4) = 0", "x(x + 2)(x + 2) = 0", "x = 0 or x = -2"], 2, "sign_error", "x^2 - 4 factored as a square")
E(P, ["x^3 - 4x = 0", "x(x - 2)(x + 2) = 0", "x = 2 or x = -2"], 2, "lost_solution", "ignored the factor x")
C(P, ["x(x^2 - 4) = 0", "x = 0 or x^2 = 4", "x = 0 or x = ±2"], "split the product then took square roots")
I(P, ["x^3 - 4x = 0", "x(x - 2)(x + 2) = 0"], "factored fully, roots not read off")

# ======================================================================
# equations: rational and radical
# ======================================================================
P = "eq-rational-01"
E(P, ["3/(x - 2) + 1/(x - 2) = 1", "4/(x - 2) = 1", "4 = x - 2", "x = 6"], 0, "sign_error", "moved the fraction with the wrong sign")
E(P, ["3 = (x - 2) + 1", "3 = x - 1", "x = 3"], 2, "arithmetic_slip", "3 + 1 written as 3")
C(P, ["3/(x - 2) - 1/(x - 2) = 1", "2/(x - 2) = 1", "2 = x - 2", "x = 4"], "collected the fractions first")
I(P, ["3 = (x - 2) + 1", "3 = x - 1"], "cleared the denominators, not solved")

P = "eq-radical-01"
E(P, ["x + 2 = x^2", "x^2 - x - 2 = 0", "(x - 2)(x + 1) = 0", "x = 2 or x = -1"], 3, "extraneous_solution", "squared and never checked the roots")
E(P, ["x^2 = x + 2", "x = 2 or x = -1"], 1, "extraneous_solution", "squared then jumped to both roots")
E(P, ["x + 2 = x^2", "x^2 - x - 2 = 0", "x = 2 or x = -1"], 2, "extraneous_solution", "solved the quadratic, no check")
E(P, ["x + 2 = x^2", "x^2 + x - 2 = 0", "(x + 2)(x - 1) = 0", "x = -2 or x = 1"], 1, "sign_error", "moved the terms with the wrong signs")
C(P, ["x + 2 = x^2", "x^2 - x - 2 = 0", "(x - 2)(x + 1) = 0", "x = 2 or x = -1", "x = 2"], "checked and rejected x = -1")
I(P, ["x + 2 = x^2", "x^2 - x - 2 = 0"], "squared and rearranged only")

# ======================================================================
# derivatives
# ======================================================================
P = "deriv-power-01"
E(P, ["5x^5 - 6x + 4"], 0, "power_rule_error", "kept the exponent 5")
E(P, ["5x^4 - 6x"], 0, "dropped_term", "forgot the derivative of 4x")
E(P, ["d/dx(x^5) - 3 d/dx(x^2) + 4 d/dx(x)", "5x^4 + 6x + 4"], 1, "sign_error", "lost the minus on the middle term")
C(P, ["5x^4 - 3(2x) + 4*1", "5x^4 - 6x + 4"], "multiplied out the constants")
I(P, ["d/dx(x^5) - 3 d/dx(x^2) + 4 d/dx(x)"], "split the derivative, did not evaluate")

P = "deriv-power-02"
E(P, ["12x^3 + 1/x^2"], 0, "sign_error", "missed the negative from the power rule")
E(P, ["12x^3 - 1/x"], 0, "power_rule_error", "did not lower the exponent of 1/x")
E(P, ["12x^3"], 0, "dropped_term", "treated 1/x as a constant")
I(P, ["d/dx(3x^4) + d/dx(x^(-1))"], "rewrote 1/x as a power, no derivative")

P = "deriv-product-01"
E(P, ["2x cos(x)"], 0, "product_rule_error", "multiplied the two derivatives")
E(P, ["d/dx(x^2) sin(x) + x^2 d/dx(sin(x))", "2x sin(x) + x^2 (-cos(x))"], 1, "trig_derivative_error", "derivative of sin written as -cos")
E(P, ["2x sin(x)"], 0, "dropped_term", "only differentiated the first factor")
C(P, ["2x sin x + x^2 cos x"], "no brackets around the trig argument")

P = "deriv-product-02"
E(P, ["1 * 1/x", "1/x"], 0, "product_rule_error", "multiplied the derivatives")
E(P, ["1*ln(x) + x*1", "ln(x) + x"], 0, "exp_log_error", "derivative of ln x written as 1")
C(P, ["ln(x) + x/x", "ln(x) + 1"], "cancelled x/x at the end")

P = "deriv-quotient-01"
E(P, ["((x^2 + 1) + x*2x)/(x^2 + 1)^2", "(3x^2 + 1)/(x^2 + 1)^2"], 0, "quotient_rule_error", "plus instead of minus in the numerator")
E(P, ["(x*2x - (x^2 + 1))/(x^2 + 1)^2", "(x^2 - 1)/(x^2 + 1)^2"], 0, "quotient_rule_error", "numerator order swapped")
E(P, ["1/(2x)"], 0, "quotient_rule_error", "divided the derivatives")
E(P, ["((x^2 + 1) - 2x^2)/(x^2 + 1)^2", "(x^2 - 1)/(x^2 + 1)^2"], 1, "sign_error", "wrote the numerator with the wrong sign")

P = "deriv-quotient-02"
E(P, ["(sin(x) - x cos(x))/x^2"], 0, "quotient_rule_error", "numerator order swapped")
E(P, ["cos(x)/1"], 0, "quotient_rule_error", "divided the derivatives")
E(P, ["(-cos(x) x - sin(x))/x^2"], 0, "trig_derivative_error", "derivative of sin written as -cos")
I(P, ["(d/dx(sin(x)) x - sin(x) d/dx(x))/x^2"], "set up the quotient rule, no derivatives taken")

P = "deriv-chain-01"
E(P, ["5(2x + 1)^4"], 0, "missing_chain_rule", "forgot the inner derivative 2")
E(P, ["10(2x + 1)^5"], 0, "power_rule_error", "did not lower the exponent")
E(P, ["5(2x + 1)^4 * 2", "12(2x + 1)^4"], 1, "arithmetic_slip", "5 times 2 written as 12")
I(P, ["5(2x + 1)^4 d/dx(2x + 1)"], "outer derivative only, inner left unevaluated")

P = "deriv-chain-02"
E(P, ["cos(3x^2)"], 0, "missing_chain_rule", "no inner derivative")
E(P, ["cos(3x^2) * 3x"], 0, "power_rule_error", "inner derivative of 3x^2 written as 3x")
E(P, ["-cos(3x^2) 6x"], 0, "trig_derivative_error", "derivative of sin written as -cos")

P = "deriv-chain-03"
E(P, ["1/(x^2 + 1)"], 0, "missing_chain_rule", "no inner derivative")
E(P, ["1/x * 2x", "2"], 0, "exp_log_error", "wrote 1/x instead of 1 over the inside")
E(P, ["-2x/(x^2 + 1)"], 0, "sign_error", "extra minus sign")
C(P, ["d/dx(x^2 + 1)/(x^2 + 1)", "2x/(x^2 + 1)"], "used the u'/u form")

P = "deriv-exp-01"
E(P, ["5e^(2x)"], 0, "exp_log_error", "exponential left unchanged, no factor 2")
E(P, ["5 e^(2x) * 2", "7e^(2x)"], 1, "arithmetic_slip", "5 times 2 written as 7")
C(P, ["5 exp(2x) * 2", "10 exp(2x)"], "exp notation")

P = "deriv-trig-01"
E(P, ["sec(4x) * 4"], 0, "trig_derivative_error", "derivative of tan written as sec")
E(P, ["sec(4x)^2"], 0, "missing_chain_rule", "no inner derivative 4")
E(P, ["sec(4x)^2 * 4x"], 0, "power_rule_error", "inner derivative of 4x written as 4x")
C(P, ["4 sec^2(4x)"], "textbook sec^2 notation")

P = "deriv-combo-01"
E(P, ["2x * 3e^(3x)"], 0, "product_rule_error", "multiplied the two derivatives")
E(P, ["2x e^(3x) + x^2 e^(3x)"], 0, "exp_log_error", "derivative of e^(3x) left as e^(3x)")
E(P, ["2x e^(3x)"], 0, "dropped_term", "only differentiated x^2")
C(P, ["d/dx(x^2) e^(3x) + x^2 d/dx(e^(3x))", "2x e^(3x) + x^2 * 3e^(3x)", "e^(3x)(2x + 3x^2)"], "factored out the exponential")

P = "deriv-combo-02"
E(P, ["cos(x) * (-sin(2x))"], 0, "product_rule_error", "multiplied the two derivatives")
E(P, ["cos(x) cos(2x) - sin(x) sin(2x)"], 0, "missing_chain_rule", "no factor 2 from cos(2x)")
E(P, ["cos(x) cos(2x) + 2 sin(x) sin(2x)"], 0, "trig_derivative_error", "derivative of cos written as +sin")
I(P, ["cos(x) cos(2x) + sin(x) d/dx(cos(2x))"], "product rule applied, last derivative not taken")

# ======================================================================
# integrals
# ======================================================================
P = "int-power-01"
E(P, ["2x^3 - 4x^2 + 5x + C"], 0, "integration_error", "forgot to divide -4x^2 by 2")
E(P, ["6x^3 - 2x^2 + 5x + C"], 0, "integration_error", "forgot to divide 6x^3 by 3")
E(P, ["2x^3 - 2x^2 + C"], 0, "dropped_term", "lost the 5x term")
E(P, ["2x^3 + 2x^2 + 5x + C"], 0, "sign_error", "lost the minus on the middle term")
C(P, ["2x^3 - 2x^2 + 5x"], "correct but no + C")

P = "int-power-02"
E(P, ["x^4/4 + 1/x + C"], 0, "sign_error", "missed the minus from x^(-1)/(-1)")
E(P, ["x^4/4 + ln(x^2) + C"], 0, "integration_error", "used the log rule for x^(-2)")
E(P, ["x^4/4 - 1/x^3 + C"], 0, "integration_error", "lowered the exponent instead of raising")

P = "int-usub-01"
E(P, ["x^2 sin(x^2) + C"], 0, "integration_error", "integrated 2x and cos separately")
E(P, ["cos(x^2) + C"], 0, "integration_error", "integral of cos written as cos")
C(P, ["sin(x^2) + C"], "straight u-substitution")

P = "int-usub-02"
E(P, ["(x^2 + 1)^4/4 + C"], 0, "integration_error", "forgot the factor 1/2 from du")
E(P, ["x^2/2 (x^2 + 1)^4/4 + C"], 0, "integration_error", "integrated each factor separately")
E(P, ["(x^2 + 1)^4/6 + C"], 0, "arithmetic_slip", "2 times 4 written as 6")
C(P, ["(1/2)(x^2 + 1)^4/4 + C", "(x^2 + 1)^4/8 + C"], "showed the 1/2 factor first")

P = "int-exp-01"
E(P, ["12e^(3x) + C"], 0, "integration_error", "multiplied by 3 instead of dividing")
E(P, ["4e^(3x+1)/(3x+1) + C"], 0, "exp_log_error", "applied the power rule to e^(3x)")
C(P, ["4/3 e^(3x) + C"], "fraction coefficient first")

P = "int-log-01"
E(P, ["ln(3x) + x^2 + C"], 0, "integration_error", "pulled the 3 inside the log")
E(P, ["3 ln(x) + 2x^2 + C"], 0, "integration_error", "forgot to divide 2x by 2")
C(P, ["3 ln(x) + 2x^2/2 + C", "3 ln(x) + x^2 + C"], "simplified 2x^2/2")

P = "int-trig-01"
E(P, ["cos(x) - 2 sin(x) + C"], 0, "sign_error", "integral of sin written as +cos")
E(P, ["-cos(x) + 2 sin(x) + C"], 0, "sign_error", "sign of the second term flipped")
E(P, ["-sin(x) - 2 sin(x) + C"], 0, "integration_error", "integral of sin written as -sin")
C(P, ["-cos x - 2 sin x + C"], "no brackets around trig arguments")


# ======================================================================
# verification (SymPy only, via mlib; the engine is never called)
# ======================================================================
def parse_line(problem, text):
    """Raise if the line cannot be read (used for lines after the first error)."""
    if problem["type"] == "solve":
        for p in mlib.line_pieces(text):
            mlib.piece_eq(p)
    else:
        mlib.pm(text)


def verify(case, problem, target):
    """Return a list of problems (empty when the case is consistent)."""
    steps, kind = case["steps"], case["kind"]
    squaring = "squaring" in problem["skills"]
    n = len(steps)
    bad = []

    def ok(i, line, last_strict=True):
        allow = squaring and not (last_strict and i == n - 1)
        return mlib.line_matches(problem, line, target, allow_superset=allow)

    if kind == "error":
        idx = case["idx"]
        for i in range(idx):
            if not ok(i, steps[i], last_strict=False):
                bad.append(f"line {i} should be correct but is not: {steps[i]}")
        wrong = steps[idx]
        if problem["type"] == "solve" and case["type"] == "extraneous_solution":
            if idx != n - 1:
                bad.append("extraneous line must be the last line")
            s = mlib.solution_set(wrong)
            if mlib.line_matches(problem, wrong, target):
                bad.append("extraneous line is a strict match")
            if not (mlib.sets_subset(target, s) and not mlib.sets_equal(s, target)):
                bad.append("extraneous line does not have extra roots")
        else:
            if mlib.line_matches(problem, wrong, target, allow_superset=squaring):
                bad.append(f"line {idx} should be wrong but matches: {wrong}")
        for i in range(idx + 1, n):
            parse_line(problem, steps[i])
    else:
        for i, line in enumerate(steps):
            # incomplete runs never have a final answer, so superset is fine everywhere
            strict_last = kind == "correct"
            if not ok(i, line, last_strict=strict_last):
                bad.append(f"line {i} should be correct but is not: {line}")
        fin = mlib.is_finished(problem, steps[-1])
        if kind == "correct" and not fin:
            bad.append("last line is not finished")
        if kind == "incomplete" and fin:
            bad.append("last line is finished (not incomplete)")
    return bad


def main() -> int:
    problems = {p["id"]: p for p in json.loads((ROOT / "data" / "problems.json").read_text())}
    failures = []
    out = []
    for n, c in enumerate(CASES, 1):
        cid = f"real-{n:03d}"
        pr = problems.get(c["problem_id"])
        if pr is None:
            failures.append((cid, "unknown problem"))
            continue
        try:
            msgs = verify(c, pr, mlib.target_of(pr))
        except Exception as exc:  # parse or solve failure counts as a failed case
            msgs = [f"exception {type(exc).__name__}: {exc}"]
        if msgs:
            failures.append((cid, f"{c['problem_id']} {c['steps']} :: " + "; ".join(msgs)))
            continue
        final = {"error": "incorrect", "correct": "correct", "incomplete": "incomplete"}[c["kind"]]
        out.append({
            "id": cid,
            "problem_id": c["problem_id"],
            "kind": c["kind"],
            "steps": c["steps"],
            "expected_first_error_index": c["idx"],
            "expected_type": c["type"],
            "expected_final_status": final,
            "operator": None,
            "style": "hand-written",
            "note": c["note"],
        })

    # notation extension (eval/real_cases_notation.py): ids rn-NNN, "set": "notation", verified with its own reader
    import real_cases_notation
    n_recs, n_fail = real_cases_notation.build(problems)
    out.extend(n_recs)
    failures.extend(n_fail)
    print(f"notation extension: {len(n_recs)} cases, {Counter(r['kind'] for r in n_recs)}")

    kinds = Counter(c["kind"] for c in CASES)
    types = Counter(c["type"] for c in CASES if c["kind"] == "error")
    per_problem = Counter(c["problem_id"] for c in CASES)
    if len(CASES) < 120:
        failures.append(("coverage", f"only {len(CASES)} cases"))
    for pid in problems:
        if per_problem[pid] < 2:
            failures.append(("coverage", f"problem {pid} has {per_problem[pid]} cases"))
    for t in TYPES:
        if types[t] < 1:
            failures.append(("coverage", f"no case for type {t}"))

    if failures:
        print(f"{len(failures)} FAILED", file=sys.stderr)
        for cid, msg in failures:
            print(f"  {cid}: {msg}", file=sys.stderr)
        return 1

    OUT.write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in out))
    print(f"wrote {len(out)} cases to {OUT}")
    print("kinds:", dict(kinds))
    print("types:", dict(types))
    return 0


if __name__ == "__main__":
    sys.exit(main())
