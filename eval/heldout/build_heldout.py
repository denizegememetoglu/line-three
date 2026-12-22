#!/usr/bin/env python
"""Hand-written held-out attempts for Line Three. Writes heldout_cases.jsonl.

Every attempt is data below. Ground truth (status, first wrong line index,
taxonomy type, acceptable alternative types) was decided by the author from
the mathematics, then machine-checked by verify_heldout.py with independent
SymPy checks. Bank problems are referenced by id; new problems are inline.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BANK = {p["id"]: p for p in json.load(open(ROOT / "data" / "problems.json"))}

TOPIC = {"simplify": "algebra", "expand": "algebra", "factor": "algebra",
         "solve": "equations", "derivative": "derivatives", "integral": "integrals"}

NEW = {}


def N(pid, typ, prompt, expr, ref, answer, diff, skills, equation=None):
    NEW[pid] = {"id": pid, "topic": TOPIC[typ], "type": typ, "title": pid, "prompt": prompt,
                "expr": None if typ == "solve" else expr,
                "equation": equation if typ == "solve" else None,
                "var": "x", "difficulty": diff, "reference_steps": ref,
                "answer": answer, "skills": skills}


# ----------------------------------------------------------------- new problems
N("hn-der-01", "derivative", "Differentiate f(x) = cos(5x^3)", "cos(5x^3)",
  ["-sin(5x^3) * d/dx(5x^3)", "-sin(5x^3) * 15x^2", "-15x^2 sin(5x^3)"], "-15x^2 sin(5x^3)", 2, ["chain rule", "trig derivatives"])
N("hn-der-02", "derivative", "Differentiate f(x) = (x^2 + 3)^4", "(x^2 + 3)^4",
  ["4(x^2 + 3)^3 * d/dx(x^2 + 3)", "4(x^2 + 3)^3 * 2x", "8x(x^2 + 3)^3"], "8x(x^2 + 3)^3", 2, ["chain rule", "power rule"])
N("hn-der-03", "derivative", "Differentiate f(x) = x e^(-x)", "x e^(-x)",
  ["d/dx(x) e^(-x) + x d/dx(e^(-x))", "e^(-x) - x e^(-x)", "e^(-x)(1 - x)"], "e^(-x)(1 - x)", 3, ["product rule", "chain rule"])
N("hn-der-04", "derivative", "Differentiate f(x) = ln(sin(x))", "ln(sin(x))",
  ["1/sin(x) * d/dx(sin(x))", "1/sin(x) * cos(x)", "cos(x)/sin(x)"], "cos(x)/sin(x)", 3, ["chain rule", "log derivatives"])
N("hn-der-05", "derivative", "Differentiate f(x) = sqrt(4x + 1)", "sqrt(4x + 1)",
  ["1/(2 sqrt(4x + 1)) * d/dx(4x + 1)", "1/(2 sqrt(4x + 1)) * 4", "2/sqrt(4x + 1)"], "2/sqrt(4x + 1)", 3, ["chain rule", "power rule"])
N("hn-der-06", "derivative", "Differentiate f(x) = x^3 cos(x)", "x^3 cos(x)",
  ["d/dx(x^3) cos(x) + x^3 d/dx(cos(x))", "3x^2 cos(x) - x^3 sin(x)"], "3x^2 cos(x) - x^3 sin(x)", 2, ["product rule", "trig derivatives"])
N("hn-der-07", "derivative", "Differentiate f(x) = (x + 1)/(x - 2)", "(x + 1)/(x - 2)",
  ["(d/dx(x + 1)(x - 2) - (x + 1) d/dx(x - 2))/(x - 2)^2", "((x - 2) - (x + 1))/(x - 2)^2", "-3/(x - 2)^2"], "-3/(x - 2)^2", 2, ["quotient rule"])
N("hn-der-08", "derivative", "Differentiate f(x) = sec(2x)", "sec(2x)",
  ["sec(2x) tan(2x) * d/dx(2x)", "2 sec(2x) tan(2x)"], "2 sec(2x) tan(2x)", 3, ["trig derivatives", "chain rule"])
N("hn-der-09", "derivative", "Differentiate f(x) = 7x^3 - 2/x^2", "7x^3 - 2/x^2",
  ["7 d/dx(x^3) - 2 d/dx(x^(-2))", "21x^2 + 4/x^3"], "21x^2 + 4/x^3", 2, ["power rule", "negative exponents"])
N("hn-der-10", "derivative", "Differentiate f(x) = e^x sin(2x)", "e^x sin(2x)",
  ["d/dx(e^x) sin(2x) + e^x d/dx(sin(2x))", "e^x sin(2x) + e^x cos(2x) * 2", "e^x sin(2x) + 2e^x cos(2x)"], "e^x sin(2x) + 2e^x cos(2x)", 3, ["product rule", "chain rule"])
N("hn-der-11", "derivative", "Differentiate f(x) = cos^2(x)", "cos^2(x)",
  ["2cos(x) * d/dx(cos(x))", "2cos(x) * (-sin(x))", "-2 cos(x) sin(x)"], "-2 cos(x) sin(x)", 3, ["chain rule", "trig derivatives"])
N("hn-der-12", "derivative", "Differentiate f(x) = x^2/(3x + 1)", "x^2/(3x + 1)",
  ["(2x(3x + 1) - x^2 * 3)/(3x + 1)^2", "(6x^2 + 2x - 3x^2)/(3x + 1)^2", "(3x^2 + 2x)/(3x + 1)^2"], "(3x^2 + 2x)/(3x + 1)^2", 3, ["quotient rule"])
N("hn-der-13", "derivative", "Differentiate f(x) = (5x - 2)^3", "(5x - 2)^3",
  ["3(5x - 2)^2 * 5", "15(5x - 2)^2"], "15(5x - 2)^2", 1, ["chain rule", "power rule"])
N("hn-der-14", "derivative", "Differentiate f(x) = 1/x^3 + sqrt(x)", "1/x^3 + sqrt(x)",
  ["-3/x^4 + 1/(2 sqrt(x))"], "-3/x^4 + 1/(2 sqrt(x))", 2, ["power rule", "negative exponents"])

N("hn-int-01", "integral", "Find the integral of 8x^3 - 6x^2 + 2 dx", "8x^3 - 6x^2 + 2",
  ["8x^4/4 - 6x^3/3 + 2x + C", "2x^4 - 2x^3 + 2x + C"], "2x^4 - 2x^3 + 2x + C", 1, ["power rule"])
N("hn-int-02", "integral", "Find the integral of 3x^2 e^(x^3) dx", "3x^2 e^(x^3)",
  ["e^(x^3) + C"], "e^(x^3) + C", 3, ["u-substitution", "exponential integrals"])
N("hn-int-03", "integral", "Find the integral of sin(4x) dx", "sin(4x)",
  ["-cos(4x)/4 + C"], "-cos(4x)/4 + C", 2, ["trig integrals"])
N("hn-int-04", "integral", "Find the integral of 5/x - 1/x^2 dx, for x > 0", "5/x - 1/x^2",
  ["5 ln(x) + 1/x + C"], "5 ln(x) + 1/x + C", 2, ["log integrals", "power rule"])
N("hn-int-05", "integral", "Find the integral of 6x(x^2 - 4)^2 dx", "6x(x^2 - 4)^2",
  ["3 (x^2 - 4)^3/3 + C", "(x^2 - 4)^3 + C"], "(x^2 - 4)^3 + C", 3, ["u-substitution", "power rule"])
N("hn-int-06", "integral", "Find the integral of 2e^(5x) - cos(x) dx", "2e^(5x) - cos(x)",
  ["2e^(5x)/5 - sin(x) + C"], "2e^(5x)/5 - sin(x) + C", 2, ["exponential integrals", "trig integrals"])
N("hn-int-07", "integral", "Find the integral of 3 sec^2(x) dx", "3 sec^2(x)",
  ["3 tan(x) + C"], "3 tan(x) + C", 1, ["trig integrals"])
N("hn-int-08", "integral", "Find the integral of x/(x^2 + 1) dx", "x/(x^2 + 1)",
  ["(1/2) ln(x^2 + 1) + C"], "(1/2) ln(x^2 + 1) + C", 3, ["u-substitution", "log integrals"])
N("hn-int-09", "integral", "Find the integral of sqrt(x) dx", "sqrt(x)",
  ["x^(3/2)/(3/2) + C", "2x^(3/2)/3 + C"], "2x^(3/2)/3 + C", 2, ["power rule", "fractional exponents"])

N("hn-sim-01", "simplify", "Simplify (x^2 - 16)/(x + 4)", "(x^2 - 16)/(x + 4)",
  ["(x - 4)(x + 4)/(x + 4)", "x - 4"], "x - 4", 1, ["difference of squares", "cancelling"])
N("hn-sim-02", "simplify", "Simplify 4(x - 1) - 3(2x + 5)", "4(x - 1) - 3(2x + 5)",
  ["4x - 4 - 6x - 15", "-2x - 19"], "-2x - 19", 2, ["distribution", "signs"])
N("hn-sim-03", "simplify", "Simplify (x^3)^2 / x^4", "(x^3)^2 / x^4",
  ["x^6 / x^4", "x^2"], "x^2", 2, ["exponent rules"])
N("hn-sim-04", "simplify", "Write 2/(x - 1) - 3/(x + 2) as a single fraction", "2/(x - 1) - 3/(x + 2)",
  ["(2(x + 2) - 3(x - 1))/((x - 1)(x + 2))", "(2x + 4 - 3x + 3)/((x - 1)(x + 2))", "(7 - x)/((x - 1)(x + 2))"], "(7 - x)/((x - 1)(x + 2))", 3, ["fractions", "common denominator"])
N("hn-sim-05", "simplify", "Simplify (9x^3 - 6x^2)/(3x)", "(9x^3 - 6x^2)/(3x)",
  ["9x^3/(3x) - 6x^2/(3x)", "3x^2 - 2x"], "3x^2 - 2x", 2, ["fractions", "exponent rules"])
N("hn-sim-06", "simplify", "Simplify (x^2 + 5x + 6)/(x + 2)", "(x^2 + 5x + 6)/(x + 2)",
  ["(x + 2)(x + 3)/(x + 2)", "x + 3"], "x + 3", 2, ["factoring", "cancelling"])
N("hn-sim-07", "simplify", "Simplify x/(x + 3) + 3/(x + 3)", "x/(x + 3) + 3/(x + 3)",
  ["(x + 3)/(x + 3)", "1"], "1", 1, ["fractions", "cancelling"])

N("hn-exp-01", "expand", "Expand (x + 4)^2", "(x + 4)^2",
  ["(x + 4)(x + 4)", "x^2 + 4x + 4x + 16", "x^2 + 8x + 16"], "x^2 + 8x + 16", 1, ["binomial square"])
N("hn-exp-02", "expand", "Expand (3x - 2)(x + 5)", "(3x - 2)(x + 5)",
  ["3x^2 + 15x - 2x - 10", "3x^2 + 13x - 10"], "3x^2 + 13x - 10", 1, ["FOIL", "signs"])
N("hn-exp-03", "expand", "Expand -2(x - 3)(x + 1)", "-2(x - 3)(x + 1)",
  ["-2(x^2 - 2x - 3)", "-2x^2 + 4x + 6"], "-2x^2 + 4x + 6", 2, ["FOIL", "distribution", "signs"])
N("hn-exp-04", "expand", "Expand (x - 1)^3", "(x - 1)^3",
  ["(x - 1)(x^2 - 2x + 1)", "x^3 - 2x^2 + x - x^2 + 2x - 1", "x^3 - 3x^2 + 3x - 1"], "x^3 - 3x^2 + 3x - 1", 3, ["binomial cube"])
N("hn-exp-05", "expand", "Expand x(2x - 1)(x + 4)", "x(2x - 1)(x + 4)",
  ["x(2x^2 + 7x - 4)", "2x^3 + 7x^2 - 4x"], "2x^3 + 7x^2 - 4x", 2, ["FOIL", "distribution"])
N("hn-exp-06", "expand", "Expand (x^2 - x + 2)(x + 3)", "(x^2 - x + 2)(x + 3)",
  ["x^3 + 3x^2 - x^2 - 3x + 2x + 6", "x^3 + 2x^2 - x + 6"], "x^3 + 2x^2 - x + 6", 3, ["distribution", "like terms"])

N("hn-fac-01", "factor", "Factor x^2 - 11x + 24", "x^2 - 11x + 24",
  ["(x - 3)(x - 8)"], "(x - 3)(x - 8)", 1, ["trinomials"])
N("hn-fac-02", "factor", "Factor 9x^2 - 16", "9x^2 - 16",
  ["(3x)^2 - 4^2", "(3x - 4)(3x + 4)"], "(3x - 4)(3x + 4)", 2, ["difference of squares"])
N("hn-fac-03", "factor", "Factor 3x^2 + 10x + 8", "3x^2 + 10x + 8",
  ["3x^2 + 6x + 4x + 8", "3x(x + 2) + 4(x + 2)", "(3x + 4)(x + 2)"], "(3x + 4)(x + 2)", 3, ["trinomials", "grouping"])
N("hn-fac-04", "factor", "Factor 2x^3 - 8x", "2x^3 - 8x",
  ["2x(x^2 - 4)", "2x(x - 2)(x + 2)"], "2x(x - 2)(x + 2)", 2, ["common factor", "difference of squares"])
N("hn-fac-05", "factor", "Factor x^3 - 5x^2 + 2x - 10", "x^3 - 5x^2 + 2x - 10",
  ["x^2(x - 5) + 2(x - 5)", "(x^2 + 2)(x - 5)"], "(x^2 + 2)(x - 5)", 2, ["grouping"])
N("hn-fac-06", "factor", "Factor 5x^2 - 20x + 20", "5x^2 - 20x + 20",
  ["5(x^2 - 4x + 4)", "5(x - 2)^2"], "5(x - 2)^2", 2, ["common factor", "perfect squares"])

N("hn-sol-01", "solve", "Solve 4x - 7 = 2x + 9", None,
  ["4x - 2x = 9 + 7", "2x = 16", "x = 8"], "x = 8", 1, ["linear equations"], equation="4x - 7 = 2x + 9")
N("hn-sol-02", "solve", "Solve 5(x + 2) = 3x - 4", None,
  ["5x + 10 = 3x - 4", "2x = -14", "x = -7"], "x = -7", 2, ["linear equations", "distribution"], equation="5(x + 2) = 3x - 4")
N("hn-sol-03", "solve", "Solve x^2 + 2x - 15 = 0", None,
  ["(x + 5)(x - 3) = 0", "x = -5 or x = 3"], "x = -5 or x = 3", 1, ["quadratics", "factoring"], equation="x^2 + 2x - 15 = 0")
N("hn-sol-04", "solve", "Solve x^2 = 7x", None,
  ["x^2 - 7x = 0", "x(x - 7) = 0", "x = 0 or x = 7"], "x = 0 or x = 7", 2, ["quadratics", "zero product"], equation="x^2 = 7x")
N("hn-sol-05", "solve", "Solve 6x^2 - x - 2 = 0", None,
  ["(3x - 2)(2x + 1) = 0", "x = 2/3 or x = -1/2"], "x = 2/3 or x = -1/2", 3, ["quadratics", "factoring"], equation="6x^2 - x - 2 = 0")
N("hn-sol-06", "solve", "Solve 2x^2 = 50", None,
  ["x^2 = 25", "x = ±5"], "x = ±5", 1, ["quadratics", "square roots"], equation="2x^2 = 50")
N("hn-sol-07", "solve", "Solve x^2 + 6x + 4 = 0 with the quadratic formula", None,
  ["x = (-6 ± sqrt(36 - 16))/2", "x = (-6 ± sqrt(20))/2", "x = -3 ± sqrt(5)"], "x = -3 ± sqrt(5)", 3, ["quadratic formula", "radicals"], equation="x^2 + 6x + 4 = 0")
N("hn-sol-08", "solve", "Solve x^3 = 9x", None,
  ["x^3 - 9x = 0", "x(x - 3)(x + 3) = 0", "x = 0 or x = 3 or x = -3"], "x = 0 or x = 3 or x = -3", 3, ["factoring", "zero product"], equation="x^3 = 9x")
N("hn-sol-09", "solve", "Solve 2/(x + 1) = 1 - 1/(x + 1), x ≠ -1", None,
  ["2 = (x + 1) - 1", "2 = x", "x = 2"], "x = 2", 3, ["rational equations"], equation="2/(x + 1) = 1 - 1/(x + 1)")
N("hn-sol-10", "solve", "Solve sqrt(2x + 3) = x", None,
  ["2x + 3 = x^2", "x^2 - 2x - 3 = 0", "(x - 3)(x + 1) = 0", "x = 3"], "x = 3", 3, ["radical equations", "extraneous solutions"], equation="sqrt(2x + 3) = x")
N("hn-sol-11", "solve", "Solve (x + 1)/2 + x/4 = 4", None,
  ["2(x + 1) + x = 16", "3x + 2 = 16", "3x = 14", "x = 14/3"], "x = 14/3", 2, ["linear equations", "fractions"], equation="(x + 1)/2 + x/4 = 4")
N("hn-sol-12", "solve", "Solve x/3 - 1 = x/6 + 1", None,
  ["2x - 6 = x + 6", "x = 12"], "x = 12", 2, ["linear equations", "fractions"], equation="x/3 - 1 = x/6 + 1")
N("hn-sol-13", "solve", "Solve 3x^2 - 12 = 0", None,
  ["3x^2 = 12", "x^2 = 4", "x = ±2"], "x = ±2", 1, ["quadratics", "square roots"], equation="3x^2 - 12 = 0")
N("hn-sol-14", "solve", "Solve x(x - 4) = 12", None,
  ["x^2 - 4x = 12", "x^2 - 4x - 12 = 0", "(x - 6)(x + 2) = 0", "x = 6 or x = -2"], "x = 6 or x = -2", 3, ["quadratics", "zero product"], equation="x(x - 4) = 12")

# --------------------------------------------------------------------- attempts
CASES = []


def c(pid, steps, status, idx=None, typ=None, alt=(), note=None):
    CASES.append(dict(pid=pid, steps=steps, status=status, idx=idx, typ=typ, alt=list(alt), note=note))


OK, WR, INC = "correct", "incorrect", "incomplete"

# ---- bank: simplify
c("alg-simplify-01", ["(x-3)(x+3)/(x-3)", "x+3"], OK)
c("alg-simplify-01", ["x^2/x - 9/3", "x - 3"], WR, 0, "fraction_error", ["dropped_term"])
c("alg-simplify-01", ["(x - 3)(x + 3)/(x - 3)"], INC)
c("alg-simplify-02", ["5x - x + 4", "4x + 4"], OK)
c("alg-simplify-02", ["5x - x + 4", "4x - 4"], WR, 1, "sign_error", ["arithmetic_slip"])
c("alg-simplify-02", ["5x + 4"], WR, 0, "dropped_term", ["arithmetic_slip"])
c("alg-simplify-03", ["x^(2+3-4)", "x"], OK)
c("alg-simplify-03", ["x^6/x^4", "x^2"], WR, 0, "exponent_rule_error", ["arithmetic_slip"])
c("alg-simplify-03", ["x^5/x^4", "x^(5/4)"], WR, 1, "exponent_rule_error", ["fraction_error"])
c("alg-simplify-04", ["(x+1)/(x(x+1)) + x/(x(x+1))", "(2x+1)/(x(x+1))"], OK)
c("alg-simplify-04", ["2/(2x+1)"], WR, 0, "fraction_error")
c("alg-simplify-04", ["(x+1)/(x(x+1)) + x/(x(x+1))", "(x+1+x)/(x(x+1))", "2x/(x(x+1))"], WR, 2, "dropped_term", ["arithmetic_slip"])
c("alg-simplify-04", ["(x+1)/(x(x+1)) + x/(x(x+1))"], INC)
c("alg-simplify-05", ["3x+6-2x+2", "x+8"], OK)
c("alg-simplify-05", ["3x + 6 - 2x - 2", "x + 4"], WR, 0, "sign_error", ["distribution_error"])
c("alg-simplify-05", ["3x + 2 - 2x + 2", "x + 4"], WR, 0, "distribution_error", ["dropped_term"])
c("alg-simplify-06", ["4x^3/(2x) - 2x^2/(2x)", "2x^2 - x"], OK)
c("alg-simplify-06", ["4x^3/(2x) - 2x^2/(2x)", "2x^2 - x^2"], WR, 1, "exponent_rule_error", ["fraction_error", "arithmetic_slip"])
c("alg-simplify-06", ["2x^2 - 2x"], WR, 0, "arithmetic_slip", ["fraction_error", "exponent_rule_error"])
# ---- bank: expand
c("alg-expand-01", ["3(x^2 + x - 2)", "3x^2 + 3x - 6"], OK)
c("alg-expand-01", ["3(x^2 + x + 2)", "3x^2 + 3x + 6"], WR, 0, "sign_error", ["arithmetic_slip"])
c("alg-expand-01", ["(3x + 6)(3x - 3)", "9x^2 + 9x - 18"], WR, 0, "distribution_error")
c("alg-expand-01", ["3(x^2 + x - 2)"], INC)
c("alg-expand-02", ["x² + 6x + 9"], OK)
c("alg-expand-02", ["x^2 + 9"], WR, 0, "exponent_rule_error", ["distribution_error", "dropped_term"])
c("alg-expand-02", ["(x+3)(x+3)", "x^2 + 3x + 9"], WR, 1, "dropped_term", ["arithmetic_slip"])
c("alg-expand-03", ["x^2 + 5x - 2x - 10", "x^2 + 3x - 10"], OK)
c("alg-expand-03", ["x^2 + 5x - 2x + 10", "x^2 + 3x + 10"], WR, 0, "sign_error", ["arithmetic_slip"])
c("alg-expand-03", ["x^2 + 5x - 2x - 10"], INC)
c("alg-expand-04", ["2x^3 - 6x^2 + 8x"], OK)
c("alg-expand-04", ["2x^3 - 6x^2 + 4"], WR, 0, "dropped_term", ["distribution_error"])
c("alg-expand-04", ["2x^3 - 6x + 8x"], WR, 0, "exponent_rule_error", ["arithmetic_slip"])
c("alg-expand-05", ["2x^3+2x^2+6x-x^2-x-3", "2x^3+x^2+5x-3"], OK)
c("alg-expand-05", ["2x^3 + 2x^2 + 6x - x^2 - x + 3"], WR, 0, "sign_error")
c("alg-expand-05", ["2x^3+2x^2+6x-x^2-x-3", "2x^3 + x^2 + 6x - 3"], WR, 1, "arithmetic_slip", ["dropped_term"])
# ---- bank: factor
c("alg-factor-01", ["(x-7)(x+7)"], OK)
c("alg-factor-01", ["(x - 7)(x - 7)"], WR, 0, "unknown", ["sign_error"])
c("alg-factor-01", ["x^2 - 7^2"], INC)
c("alg-factor-02", ["(2x-5)(2x+5)"], OK)
c("alg-factor-02", ["(4x - 5)(4x + 5)"], WR, 0, "exponent_rule_error", ["arithmetic_slip"])
c("alg-factor-03", ["(x+3)(x+4)"], OK)
c("alg-factor-03", ["(x + 2)(x + 6)"], WR, 0, "arithmetic_slip", ["unknown"])
c("alg-factor-03", ["x^2 + 3x + 4x + 12", "x(x + 3) + 4(x + 3)"], INC)
c("alg-factor-04", ["2x^2 - 6x + x - 3", "2x(x - 3) + 1(x - 3)", "(2x + 1)(x - 3)"], OK)
c("alg-factor-04", ["(2x - 1)(x + 3)"], WR, 0, "sign_error", ["arithmetic_slip", "unknown"])
c("alg-factor-05", ["3(x^2 - 4x + 3)", "3(x - 1)(x - 3)"], OK)
c("alg-factor-05", ["3(x^2 - 4x + 3)", "3(x - 2)(x - 2)"], WR, 1, "arithmetic_slip", ["unknown"])
c("alg-factor-05", ["(x - 1)(x - 3)"], WR, 0, "dropped_term")
c("alg-factor-05", ["3(x^2 - 4x + 3)"], INC)
c("alg-factor-06", ["x^2(x + 2) + 3(x + 2)", "(x^2 + 3)(x + 2)"], OK)
c("alg-factor-06", ["x^2(x + 2) + 3(x - 2)"], WR, 0, "sign_error", ["arithmetic_slip"])
c("alg-factor-06", ["x^2(x + 2) + 3(x + 2)"], INC)
# ---- bank: solve
c("eq-linear-01", ["3x = 15", "x = 5"], OK)
c("eq-linear-01", ["3x = 25", "x = 25/3"], WR, 0, "sign_error", ["invalid_equation_step"])
c("eq-linear-01", ["3x = 15", "x = 45"], WR, 1, "arithmetic_slip", ["invalid_equation_step"])
c("eq-linear-01", ["3x = 15"], INC)
c("eq-linear-02", ["2x - 6 = x + 4", "x - 6 = 4", "x = 10"], OK)
c("eq-linear-02", ["2x - 3 = x + 4", "x = 7"], WR, 0, "distribution_error")
c("eq-linear-02", ["2x - 6 = x + 4", "x - 6 = 4", "x = 4 - 6"], WR, 2, "sign_error", ["invalid_equation_step"])
c("eq-linear-02", ["2x - 6 = x + 4", "x - 6 = 4"], INC)
c("eq-linear-03", ["3x/6 + 2x/6 = 5", "5x/6 = 5", "x = 6"], OK)
c("eq-linear-03", ["3x + 2x = 5", "5x = 5", "x = 1"], WR, 0, "invalid_equation_step", ["fraction_error", "dropped_term"])
c("eq-linear-04", ["2(2x - 1) = 3x + 6", "4x - 2 = 3x + 6", "x = 8"], OK)
c("eq-linear-04", ["2(2x - 1) = 3x + 1"], WR, 0, "invalid_equation_step", ["dropped_term", "arithmetic_slip"])
c("eq-linear-04", ["2(2x - 1) = 3x + 6", "4x - 1 = 3x + 6", "x = 7"], WR, 1, "distribution_error")
c("eq-quad-01", ["(x - 2)(x - 3) = 0", "x = 2 or x = 3"], OK)
c("eq-quad-01", ["(x + 2)(x + 3) = 0", "x = -2 or x = -3"], WR, 0, "sign_error")
c("eq-quad-01", ["(x - 2)(x - 3) = 0", "x = -2 or x = -3"], WR, 1, "sign_error")
c("eq-quad-01", ["(x - 2)(x - 3) = 0", "x = 2"], WR, 1, "lost_solution")
c("eq-quad-02", ["x^2 - 5x = 0", "x(x - 5) = 0", "x = 0, x = 5"], OK)
c("eq-quad-02", ["x = 5"], WR, 0, "lost_solution")
c("eq-quad-02", ["x^2 - 5x = 0", "x(x - 5) = 0"], INC)
c("eq-quad-03", ["(2x - 1)(x + 2) = 0", "x = 1/2 or x = -2"], OK)
c("eq-quad-03", ["(2x - 1)(x + 2) = 0", "x = 1/2 or x = 2"], WR, 1, "sign_error")
c("eq-quad-03", ["(2x + 1)(x - 2) = 0"], WR, 0, "sign_error", ["arithmetic_slip"])
c("eq-quad-04", ["x = (4 ± sqrt(16 + 4))/2", "x = (4 ± sqrt(20))/2", "x = 2 ± sqrt(5)"], OK)
c("eq-quad-04", ["x = (4 ± sqrt(16 - 4))/2"], WR, 0, "sign_error", ["arithmetic_slip"])
c("eq-quad-04", ["x = (4 ± √20)/2"], INC)
c("eq-quad-05", ["x^2 = 9", "x = ±3"], OK)
c("eq-quad-05", ["x^2 = 24"], WR, 0, "arithmetic_slip", ["invalid_equation_step"])
c("eq-quad-05", ["x^2 = 9", "x = 3"], WR, 1, "lost_solution")
c("eq-quad-05", ["x^2 = 9"], INC)
c("eq-quad-06", ["x^3 - 4x = 0", "x(x - 2)(x + 2) = 0", "x = 0 or x = 2 or x = -2"], OK)
c("eq-quad-06", ["x^2 = 4", "x = 2 or x = -2"], WR, 0, "lost_solution")
c("eq-quad-06", ["x^3 - 4x = 0", "x(x - 2)(x + 2) = 0"], INC)
c("eq-rational-01", ["3 = (x - 2) + 1", "3 = x - 1", "x = 4"], OK)
c("eq-rational-01", ["3 = x - 2 + 1", "3 = x - 1", "x = 2"], WR, 2, "sign_error", ["arithmetic_slip", "invalid_equation_step"])
c("eq-radical-01", ["x + 2 = x^2", "x^2 - x - 2 = 0", "(x - 2)(x + 1) = 0", "x = 2"], OK)
c("eq-radical-01", ["x + 2 = x^2", "(x - 2)(x + 1) = 0", "x = 2 or x = -1"], WR, 2, "extraneous_solution")
# ---- bank: derivative
c("deriv-power-01", ["f'(x) = 5x^4 - 6x + 4"], OK)
c("deriv-power-01", ["5x^4 - 6x^2 + 4"], WR, 0, "power_rule_error")
c("deriv-power-01", ["5x^5 - 6x + 4"], WR, 0, "power_rule_error")
c("deriv-power-01", ["5x^4 - 6x"], WR, 0, "dropped_term", ["power_rule_error"])
c("deriv-power-01", ["d/dx(x^5) - 3 d/dx(x^2) + 4 d/dx(x)"], INC)
c("deriv-power-02", ["12x^3 - 1/x^2"], OK)
c("deriv-power-02", ["12x^3 + 1/x^2"], WR, 0, "sign_error", ["power_rule_error"])
c("deriv-power-02", ["12x^3 + ln(x)"], WR, 0, "exp_log_error", ["power_rule_error"])
c("deriv-power-02", ["12x^3 - 1/x"], WR, 0, "power_rule_error")
c("deriv-product-01", ["2x sin(x) + x^2 cos(x)"], OK)
c("deriv-product-01", ["2x cos(x)"], WR, 0, "product_rule_error")
c("deriv-product-01", ["2x sin x - x^2 cos x"], WR, 0, "sign_error", ["trig_derivative_error"])
c("deriv-product-02", ["ln(x) + x * 1/x", "ln(x) + 1"], OK)
c("deriv-product-02", ["1/x"], WR, 0, "product_rule_error", ["exp_log_error"])
c("deriv-quotient-01", ["((x^2+1) - x*2x)/(x^2+1)^2", "(1-x^2)/(x^2+1)^2"], OK)
c("deriv-quotient-01", ["(x*2x - (x^2+1))/(x^2+1)^2"], WR, 0, "quotient_rule_error", ["sign_error"])
c("deriv-quotient-01", ["1/(2x)"], WR, 0, "quotient_rule_error")
c("deriv-quotient-02", ["(x cos(x) - sin(x))/x^2"], OK)
c("deriv-quotient-02", ["(sin(x) - x cos(x))/x^2"], WR, 0, "quotient_rule_error", ["sign_error"])
c("deriv-quotient-02", ["(x cos(x) - sin(x))/x"], WR, 0, "quotient_rule_error", ["fraction_error"])
c("deriv-chain-01", ["10(2x+1)^4"], OK)
c("deriv-chain-01", ["5(2x+1)^4"], WR, 0, "missing_chain_rule")
c("deriv-chain-01", ["10(2x+1)^5"], WR, 0, "power_rule_error")
c("deriv-chain-02", ["cos(3x^2) * 6x", "6x cos(3x^2)"], OK)
c("deriv-chain-02", ["cos(3x^2)"], WR, 0, "missing_chain_rule")
c("deriv-chain-02", ["cos(3x^2) * 3x"], WR, 0, "power_rule_error")
c("deriv-chain-02", ["-6x cos(3x^2)"], WR, 0, "trig_derivative_error", ["sign_error"])
c("deriv-chain-03", ["2x/(x^2+1)"], OK)
c("deriv-chain-03", ["1/(x^2+1)"], WR, 0, "missing_chain_rule", ["exp_log_error"])
c("deriv-chain-03", ["2x ln(x^2+1)"], WR, 0, "exp_log_error")
c("deriv-exp-01", ["10e^(2x)"], OK)
c("deriv-exp-01", ["5e^(2x)"], WR, 0, "missing_chain_rule", ["exp_log_error"])
c("deriv-exp-01", ["10x e^(2x-1)"], WR, 0, "exp_log_error", ["power_rule_error"])
c("deriv-trig-01", ["4 sec^2(4x)"], OK)
c("deriv-trig-01", ["sec^2(4x)"], WR, 0, "missing_chain_rule")
c("deriv-trig-01", ["-4 sec^2(4x)"], WR, 0, "trig_derivative_error", ["sign_error"])
c("deriv-combo-01", ["2x e^(3x) + 3x^2 e^(3x)"], OK)
c("deriv-combo-01", ["2x e^(3x) + x^2 e^(3x)"], WR, 0, "missing_chain_rule", ["exp_log_error"])
c("deriv-combo-01", ["2x * 3e^(3x)"], WR, 0, "product_rule_error")
c("deriv-combo-02", ["cos(x) cos(2x) - 2 sin(x) sin(2x)"], OK)
c("deriv-combo-02", ["cos(x) cos(2x) - sin(x) sin(2x)"], WR, 0, "missing_chain_rule")
c("deriv-combo-02", ["-2 cos(x) sin(2x)"], WR, 0, "product_rule_error")
# ---- bank: integral
c("int-power-01", ["2x^3 - 2x^2 + 5x + C"], OK)
c("int-power-01", ["6x^3/3 - 4x^2/2 + 5x + c"], OK, note="lowercase +c: parse_math rejects it, the engine integral layer accepts it; verifier maps it to C")
c("int-power-01", ["2x^3 - 4x^2 + 5x + C"], WR, 0, "integration_error", ["arithmetic_slip"])
c("int-power-01", ["12x - 4 + C"], WR, 0, "integration_error", ["power_rule_error"])
c("int-power-02", ["x^4/4 - 1/x + C"], OK)
c("int-power-02", ["x^4/4 + ln(x^2) + C"], WR, 0, "integration_error", ["exp_log_error"])
c("int-power-02", ["x^4/4 + 1/x + C"], WR, 0, "sign_error", ["integration_error"])
c("int-usub-01", ["sin(x^2) + C"], OK)
c("int-usub-01", ["-sin(x^2) + C"], WR, 0, "integration_error", ["sign_error", "trig_derivative_error"])
c("int-usub-01", ["x^2 sin(x^2) + C"], WR, 0, "integration_error")
c("int-usub-02", ["(x^2+1)^4/8 + C"], OK)
c("int-usub-02", ["(x^2+1)^4/4 + C"], WR, 0, "integration_error", ["missing_chain_rule"])
c("int-exp-01", ["4e^(3x)/3 + C"], OK)
c("int-exp-01", ["12e^(3x) + C"], WR, 0, "integration_error", ["exp_log_error"])
c("int-exp-01", ["4e^(3x) + C"], WR, 0, "integration_error", ["exp_log_error", "missing_chain_rule"])
c("int-log-01", ["3ln|x| + x^2 + C"], OK)
c("int-log-01", ["3 ln(x) + 2x^2 + C"], WR, 0, "integration_error", ["power_rule_error"])
c("int-trig-01", ["-cos(x) - 2 sin(x) + C"], OK)
c("int-trig-01", ["cos(x) - 2 sin(x) + C"], WR, 0, "integration_error", ["sign_error", "trig_derivative_error"])
c("int-trig-01", ["-cos x + 2 sin x + C"], WR, 0, "sign_error", ["integration_error", "trig_derivative_error"])

# ---- new: derivative
c("hn-der-01", ["-sin(5x^3) * 15x^2", "-15x^2 sin(5x^3)"], OK)
c("hn-der-01", ["-sin(5x^3)"], WR, 0, "missing_chain_rule")
c("hn-der-01", ["sin(5x^3) * 15x^2"], WR, 0, "trig_derivative_error", ["sign_error"])
c("hn-der-01", ["-sin(5x^3) * 5x^2"], WR, 0, "power_rule_error")
c("hn-der-01", ["-sin(5x^3) * d/dx(5x^3)"], INC)
c("hn-der-02", ["4(x^2+3)^3 * 2x", "8x(x^2+3)^3"], OK)
c("hn-der-02", ["4(x^2+3)^3"], WR, 0, "missing_chain_rule")
c("hn-der-02", ["8x(x^2+3)^4"], WR, 0, "power_rule_error")
c("hn-der-02", ["4(x^2+3)^3 * d/dx(x^2+3)"], INC)
c("hn-der-03", ["d/dx(x) e^(-x) + x d/dx(e^(-x))", "e^(-x) - x e^(-x)", "e^(-x)(1 - x)"], OK)
c("hn-der-03", ["e^(-x) + x e^(-x)"], WR, 0, "missing_chain_rule", ["sign_error", "exp_log_error"])
c("hn-der-03", ["-e^(-x)"], WR, 0, "product_rule_error", ["dropped_term"])
c("hn-der-04", ["y' = 1/sin(x) * cos(x)", "cos(x)/sin(x)"], OK)
c("hn-der-04", ["1/sin(x)"], WR, 0, "missing_chain_rule")
c("hn-der-04", ["-cos(x)/sin(x)"], WR, 0, "trig_derivative_error", ["sign_error"])
c("hn-der-05", ["1/(2 sqrt(4x+1)) * 4", "2/sqrt(4x+1)"], OK)
c("hn-der-05", ["1/(2 sqrt(4x+1))"], WR, 0, "missing_chain_rule")
c("hn-der-05", ["1/(2 sqrt(4x+1)) * 4x"], WR, 0, "power_rule_error", ["arithmetic_slip"])
c("hn-der-05", ["2 sqrt(4x+1)"], WR, 0, "power_rule_error", ["missing_chain_rule"])
c("hn-der-06", ["3x^2 cos(x) - x^3 sin(x)"], OK)
c("hn-der-06", ["3x^2 cos(x) + x^3 sin(x)"], WR, 0, "trig_derivative_error", ["sign_error"])
c("hn-der-06", ["-3x^2 sin(x)"], WR, 0, "product_rule_error")
c("hn-der-06", ["d/dx(x^3) cos(x) + x^3 d/dx(cos(x))"], INC)
c("hn-der-07", ["((x-2) - (x+1))/(x-2)^2", "-3/(x-2)^2"], OK)
c("hn-der-07", ["((x+1) - (x-2))/(x-2)^2"], WR, 0, "quotient_rule_error", ["sign_error"])
c("hn-der-07", ["((x-2) - (x+1))/(x-2)"], WR, 0, "quotient_rule_error", ["fraction_error"])
c("hn-der-07", ["1/1"], WR, 0, "quotient_rule_error")
c("hn-der-08", ["2 sec(2x) tan(2x)"], OK)
c("hn-der-08", ["sec(2x) tan(2x)"], WR, 0, "missing_chain_rule")
c("hn-der-08", ["2 tan^2(2x)"], WR, 0, "trig_derivative_error")
c("hn-der-09", ["21x^2 + 4/x^3"], OK)
c("hn-der-09", ["21x^2 - 4/x^3"], WR, 0, "sign_error", ["power_rule_error"])
c("hn-der-09", ["21x^2 + 2/x^3"], WR, 0, "arithmetic_slip", ["power_rule_error"])
c("hn-der-09", ["21x^3 + 4/x^3"], WR, 0, "power_rule_error")
c("hn-der-10", ["e^x sin(2x) + 2e^x cos(2x)"], OK)
c("hn-der-10", ["e^x cos(2x)"], WR, 0, "product_rule_error")
c("hn-der-10", ["e^x sin(2x) + e^x cos(2x)"], WR, 0, "missing_chain_rule")
c("hn-der-11", ["2cos(x) * (-sin(x))", "-2 cos(x) sin(x)"], OK)
c("hn-der-11", ["-sin^2(x)"], WR, 0, "power_rule_error", ["missing_chain_rule", "trig_derivative_error"])
c("hn-der-11", ["2 cos(x) sin(x)"], WR, 0, "trig_derivative_error", ["sign_error"])
c("hn-der-12", ["(2x(3x+1) - x^2 * 3)/(3x+1)^2", "(3x^2 + 2x)/(3x+1)^2"], OK)
c("hn-der-12", ["(2x(3x+1) - x^2)/(3x+1)^2"], WR, 0, "quotient_rule_error", ["missing_chain_rule", "dropped_term"])
c("hn-der-12", ["(x^2 * 3 - 2x(3x+1))/(3x+1)^2"], WR, 0, "quotient_rule_error", ["sign_error"])
c("hn-der-13", ["3(5x-2)^2 * 5", "15(5x-2)^2"], OK)
c("hn-der-13", ["3(5x-2)^2"], WR, 0, "missing_chain_rule")
c("hn-der-13", ["15(5x-2)^3"], WR, 0, "power_rule_error")
c("hn-der-14", ["-3/x^4 + 1/(2√x)"], OK, note="uses a unicode radical sign")
c("hn-der-14", ["-3/x^2 + 1/(2 sqrt(x))"], WR, 0, "power_rule_error")
c("hn-der-14", ["3/x^4 + 1/(2 sqrt(x))"], WR, 0, "sign_error", ["power_rule_error"])
# ---- new: integral
c("hn-int-01", ["2x^4 - 2x^3 + 2x + C"], OK)
c("hn-int-01", ["2x^4 - 2x^3 + 2 + C"], WR, 0, "integration_error", ["dropped_term"])
c("hn-int-01", ["24x^2 - 12x + C"], WR, 0, "integration_error", ["power_rule_error"])
c("hn-int-01", ["8x^4 - 6x^3 + 2x + C"], WR, 0, "integration_error", ["power_rule_error", "arithmetic_slip"])
c("hn-int-02", ["e^(x^3) + C"], OK)
c("hn-int-02", ["e^(x^3)/3 + C"], WR, 0, "integration_error", ["exp_log_error", "missing_chain_rule"])
c("hn-int-02", ["x^3 e^(x^3) + C"], WR, 0, "integration_error", ["exp_log_error"])
c("hn-int-03", ["-cos(4x)/4 + C"], OK)
c("hn-int-03", ["-4cos(4x) + C"], WR, 0, "integration_error", ["missing_chain_rule", "arithmetic_slip"])
c("hn-int-03", ["cos(4x)/4 + C"], WR, 0, "sign_error", ["integration_error", "trig_derivative_error"])
c("hn-int-04", ["5 ln(x) + 1/x + C"], OK)
c("hn-int-04", ["5ln|x| - 1/x + C"], WR, 0, "sign_error", ["integration_error"])
c("hn-int-04", ["5 ln(x) - ln(x^2) + C"], WR, 0, "integration_error", ["exp_log_error"])
c("hn-int-05", ["(x^2-4)^3 + C"], OK)
c("hn-int-05", ["(x^2-4)^3/3 + C"], WR, 0, "integration_error", ["missing_chain_rule"])
c("hn-int-05", ["6x (x^2-4)^3/3 + C"], WR, 0, "integration_error", ["power_rule_error"])
c("hn-int-06", ["2e^(5x)/5 - sin(x) + C"], OK)
c("hn-int-06", ["2e^(5x)/5 + sin(x) + C"], WR, 0, "sign_error", ["integration_error", "trig_derivative_error"])
c("hn-int-06", ["10e^(5x) - sin(x) + C"], WR, 0, "integration_error", ["exp_log_error"])
c("hn-int-07", ["3 tan(x)"], OK)
c("hn-int-07", ["3 sec(x) tan(x) + C"], WR, 0, "trig_derivative_error", ["integration_error"])
c("hn-int-08", ["1/2 * ln(x^2+1) + C"], OK)
c("hn-int-08", ["ln(x^2+1) + C"], WR, 0, "integration_error", ["missing_chain_rule", "arithmetic_slip"])
c("hn-int-08", ["ln(x^2+1)/(2x) + C"], WR, 0, "integration_error", ["fraction_error"])
c("hn-int-09", ["x^(3/2)/(3/2) + C", "2x^(3/2)/3 + C"], OK)
c("hn-int-09", ["x^(3/2) + C"], WR, 0, "integration_error", ["power_rule_error", "dropped_term"])
c("hn-int-09", ["(2/3) x^(1/2) + C"], WR, 0, "integration_error", ["power_rule_error"])
# ---- new: simplify
c("hn-sim-01", ["(x-4)(x+4)/(x+4)", "x-4"], OK)
c("hn-sim-01", ["x^2/x - 16/x", "x - 16"], WR, 0, "fraction_error", ["dropped_term"])
c("hn-sim-01", ["(x-4)(x+4)/(x+4)", "x"], WR, 1, "dropped_term", ["fraction_error", "arithmetic_slip"])
c("hn-sim-01", ["(x-4)(x+4)/(x+4)"], INC)
c("hn-sim-02", ["4x - 4 - 6x - 15", "-2x - 19"], OK)
c("hn-sim-02", ["4x - 4 - 6x + 15", "-2x + 11"], WR, 0, "sign_error", ["distribution_error"])
c("hn-sim-02", ["4x - 4 - 6x - 15", "-2x - 11"], WR, 1, "arithmetic_slip", ["sign_error"])
c("hn-sim-02", ["4x - 1 - 6x - 15", "-2x - 16"], WR, 0, "distribution_error", ["dropped_term"])
c("hn-sim-03", ["x^6/x^4", "x^2"], OK)
c("hn-sim-03", ["x^5/x^4", "x"], WR, 0, "exponent_rule_error")
c("hn-sim-03", ["x^6/x^4", "x^(6/4)"], WR, 1, "exponent_rule_error", ["fraction_error"])
c("hn-sim-03", ["x^6/x^4"], INC)
c("hn-sim-04", ["(2(x+2) - 3(x-1))/((x-1)(x+2))", "(2x + 4 - 3x + 3)/((x-1)(x+2))", "(7-x)/((x-1)(x+2))"], OK)
c("hn-sim-04", ["(2 - 3)/((x-1)(x+2))"], WR, 0, "fraction_error", ["dropped_term"])
c("hn-sim-04", ["(2(x+2) - 3(x-1))/((x-1)(x+2))", "(2x + 4 - 3x - 3)/((x-1)(x+2))", "(1-x)/((x-1)(x+2))"], WR, 1, "sign_error", ["distribution_error"])
c("hn-sim-04", ["(2(x+2) - 3(x-1))/((x-1)(x+2))"], INC)
c("hn-sim-05", ["9x^3/(3x) - 6x^2/(3x)", "3x^2 - 2x"], OK)
c("hn-sim-05", ["3x^2 - 2"], WR, 0, "exponent_rule_error", ["fraction_error"])
c("hn-sim-05", ["9x^3 - 6x^2/3"], WR, 0, "fraction_error")
c("hn-sim-06", ["(x+2)(x+3)/(x+2)", "x+3"], OK)
c("hn-sim-06", ["(x+1)(x+6)/(x+2)"], WR, 0, "arithmetic_slip", ["unknown"])
c("hn-sim-06", ["(x+2)(x+3)/(x+2)"], INC)
c("hn-sim-07", ["(x+3)/(x+3)", "1"], OK)
c("hn-sim-07", ["x/(x+3) + 3/(x+3)", "(x+3)/(2x+6)"], WR, 1, "fraction_error")
c("hn-sim-07", ["(x + 3)/(x + 3)"], INC)
# ---- new: expand
c("hn-exp-01", ["x^2 + 8x + 16"], OK)
c("hn-exp-01", ["(x+4)(x+4)", "x^2 + 4x + 16"], WR, 1, "dropped_term", ["arithmetic_slip"])
c("hn-exp-01", ["x^2 + 16"], WR, 0, "exponent_rule_error", ["distribution_error", "dropped_term"])
c("hn-exp-01", ["(x+4)(x+4)"], INC)
c("hn-exp-02", ["3x^2 + 15x - 2x - 10", "3x^2 + 13x - 10"], OK)
c("hn-exp-02", ["3x^2 + 15x - 2x + 10"], WR, 0, "sign_error")
c("hn-exp-02", ["3x^2 + 15x - 2x - 10", "3x^2 + 17x - 10"], WR, 1, "arithmetic_slip", ["sign_error"])
c("hn-exp-03", ["-2(x^2 - 2x - 3)", "-2x^2 + 4x + 6"], OK)
c("hn-exp-03", ["-2(x^2 - 2x - 3)", "-2x^2 + 4x - 6"], WR, 1, "sign_error")
c("hn-exp-03", ["-2(x^2 - 2x - 3)", "-2x^2 - 2x - 3"], WR, 1, "distribution_error")
c("hn-exp-03", ["-2(x^2 - 2x - 3)"], INC)
c("hn-exp-04", ["(x-1)(x^2 - 2x + 1)", "x^3 - 2x^2 + x - x^2 + 2x - 1", "x^3 - 3x^2 + 3x - 1"], OK)
c("hn-exp-04", ["x^3 - 1"], WR, 0, "exponent_rule_error", ["dropped_term"])
c("hn-exp-04", ["x^3 - 3x^2 + 3x + 1"], WR, 0, "sign_error")
c("hn-exp-05", ["x(2x^2 + 7x - 4)", "2x^3 + 7x^2 - 4x"], OK)
c("hn-exp-05", ["x(2x^2 + 7x - 4)", "2x^3 + 7x - 4x"], WR, 1, "distribution_error", ["exponent_rule_error"])
c("hn-exp-05", ["x(2x^2 + 9x - 4)"], WR, 0, "arithmetic_slip", ["sign_error"])
c("hn-exp-06", ["x^3 + 3x^2 - x^2 - 3x + 2x + 6", "x^3 + 2x^2 - x + 6"], OK)
c("hn-exp-06", ["x^3 + 3x^2 - x^2 - 3x + 2x + 6", "x^3 + 2x^2 - x"], WR, 1, "dropped_term")
c("hn-exp-06", ["x^3 + 3x^2 - x^2 - 3x + 2x + 3"], WR, 0, "arithmetic_slip", ["dropped_term"])
# ---- new: factor
c("hn-fac-01", ["(x-3)(x-8)"], OK)
c("hn-fac-01", ["(x + 3)(x + 8)"], WR, 0, "sign_error")
c("hn-fac-01", ["(x - 4)(x - 6)"], WR, 0, "arithmetic_slip", ["unknown"])
c("hn-fac-01", ["x^2 - 3x - 8x + 24", "x(x - 3) - 8(x - 3)"], INC)
c("hn-fac-02", ["(3x - 4)(3x + 4)"], OK)
c("hn-fac-02", ["(9x - 4)(9x + 4)"], WR, 0, "exponent_rule_error", ["arithmetic_slip"])
c("hn-fac-02", ["(3x - 4)(3x - 4)"], WR, 0, "sign_error", ["unknown"])
c("hn-fac-03", ["3x^2 + 6x + 4x + 8", "3x(x + 2) + 4(x + 2)", "(3x + 4)(x + 2)"], OK)
c("hn-fac-03", ["(3x + 2)(x + 4)"], WR, 0, "arithmetic_slip", ["unknown"])
c("hn-fac-03", ["3x^2 + 6x + 4x + 8", "3x(x + 2) + 4(x - 2)"], WR, 1, "sign_error")
c("hn-fac-03", ["3x^2 + 6x + 4x + 8", "3x(x + 2) + 4(x + 2)"], INC)
c("hn-fac-04", ["2x(x^2 - 4)", "2x(x - 2)(x + 2)"], OK)
c("hn-fac-04", ["2x(x^2 - 4)", "2x(x - 2)^2"], WR, 1, "sign_error", ["unknown"])
c("hn-fac-04", ["x(2x^2 - 8)"], INC)
c("hn-fac-04", ["2(x^2 - 4x)"], WR, 0, "exponent_rule_error", ["dropped_term"])
c("hn-fac-05", ["x^2(x - 5) + 2(x - 5)", "(x^2 + 2)(x - 5)"], OK)
c("hn-fac-05", ["x^2(x - 5) + 2(x + 5)"], WR, 0, "sign_error")
c("hn-fac-05", ["x^2(x - 5) + 2(x - 5)", "(x^2 + 2)(x + 5)"], WR, 1, "sign_error")
c("hn-fac-06", ["5(x^2 - 4x + 4)", "5(x - 2)^2"], OK)
c("hn-fac-06", ["5(x - 2)(x - 2)"], OK)
c("hn-fac-06", ["5(x^2 - 4x + 4)", "5(x - 2)(x + 2)"], WR, 1, "sign_error", ["unknown"])
c("hn-fac-06", ["5(x^2 - 4x + 5)"], WR, 0, "arithmetic_slip", ["dropped_term"])
c("hn-fac-06", ["5(x^2 - 4x + 4)"], INC)
# ---- new: solve
c("hn-sol-01", ["4x - 2x = 9 + 7", "2x = 16", "x = 8"], OK)
c("hn-sol-01", ["4x - 2x = 9 - 7", "2x = 2", "x = 1"], WR, 0, "sign_error", ["invalid_equation_step"])
c("hn-sol-01", ["4x - 2x = 9 + 7", "2x = 16", "x = 32"], WR, 2, "arithmetic_slip", ["invalid_equation_step"])
c("hn-sol-01", ["4x - 2x = 9 + 7", "2x = 16"], INC)
c("hn-sol-02", ["5x + 10 = 3x - 4", "2x = -14", "x = -7"], OK)
c("hn-sol-02", ["5x + 2 = 3x - 4", "2x = -6", "x = -3"], WR, 0, "distribution_error")
c("hn-sol-02", ["5x + 10 = 3x - 4", "2x = -6", "x = -3"], WR, 1, "sign_error", ["arithmetic_slip", "invalid_equation_step"])
c("hn-sol-02", ["5x + 10 = 3x - 4", "2x = -14"], INC)
c("hn-sol-03", ["(x+5)(x-3) = 0", "x + 5 = 0 or x - 3 = 0", "x = -5 or x = 3"], OK)
c("hn-sol-03", ["(x - 5)(x + 3) = 0", "x = 5 or x = -3"], WR, 0, "sign_error")
c("hn-sol-03", ["(x + 5)(x - 3) = 0", "x = 5 or x = 3"], WR, 1, "sign_error")
c("hn-sol-03", ["(x + 5)(x - 3) = 0", "x = 3"], WR, 1, "lost_solution")
c("hn-sol-03", ["(x + 5)(x - 3) = 0"], INC)
c("hn-sol-04", ["x^2 - 7x = 0", "x(x - 7) = 0", "x = 0 or x = 7"], OK)
c("hn-sol-04", ["x = 7"], WR, 0, "lost_solution")
c("hn-sol-04", ["x^2 - 7x = 0", "x(x - 7) = 0", "x = 7"], WR, 2, "lost_solution")
c("hn-sol-05", ["(3x - 2)(2x + 1) = 0", "x = 2/3 or x = -1/2"], OK)
c("hn-sol-05", ["(3x + 2)(2x - 1) = 0"], WR, 0, "sign_error", ["arithmetic_slip"])
c("hn-sol-05", ["(3x - 2)(2x + 1) = 0", "x = 2/3 or x = 1/2"], WR, 1, "sign_error")
c("hn-sol-05", ["(3x - 2)(2x + 1) = 0"], INC)
c("hn-sol-06", ["x^2 = 25", "x = +-5"], OK)
c("hn-sol-06", ["x^2 = 100"], WR, 0, "arithmetic_slip", ["invalid_equation_step"])
c("hn-sol-06", ["x^2 = 25", "x = 5"], WR, 1, "lost_solution")
c("hn-sol-07", ["x = (-6 ± sqrt(36 - 16))/2", "x = (-6 ± sqrt(20))/2", "x = -3 ± sqrt(5)"], OK)
c("hn-sol-07", ["x = (6 ± sqrt(36 - 16))/2"], WR, 0, "sign_error")
c("hn-sol-07", ["x = (-6 ± sqrt(36 + 16))/2"], WR, 0, "sign_error", ["arithmetic_slip"])
c("hn-sol-07", ["x = (-6 ± √20)/2"], INC)
c("hn-sol-08", ["x^3 - 9x = 0", "x(x - 3)(x + 3) = 0", "x = 0 or x = 3 or x = -3"], OK)
c("hn-sol-08", ["x^2 = 9", "x = ±3"], WR, 0, "lost_solution")
c("hn-sol-08", ["x^3 - 9x = 0", "x(x^2 - 9) = 0", "x = 0 or x = 9"], WR, 2, "exponent_rule_error", ["arithmetic_slip", "lost_solution"])
c("hn-sol-09", ["2 = (x + 1) - 1", "2 = x", "x = 2"], OK)
c("hn-sol-09", ["2 = (x + 1) + 1", "2 = x + 2", "x = 0"], WR, 0, "sign_error", ["invalid_equation_step"])
c("hn-sol-10", ["2x + 3 = x^2", "x^2 - 2x - 3 = 0", "(x - 3)(x + 1) = 0", "x = 3"], OK)
c("hn-sol-10", ["2x + 3 = x^2", "(x - 3)(x + 1) = 0", "x = 3 or x = -1"], WR, 2, "extraneous_solution")
c("hn-sol-10", ["2x + 3 = x", "x = -3"], WR, 0, "invalid_equation_step", ["exponent_rule_error"])
c("hn-sol-11", ["2(x + 1) + x = 16", "3x + 2 = 16", "3x = 14", "x = 14/3"], OK)
c("hn-sol-11", ["2(x + 1) + x = 4", "3x + 2 = 4", "x = 2/3"], WR, 0, "invalid_equation_step", ["fraction_error", "dropped_term"])
c("hn-sol-11", ["2x + 1 + x = 16", "3x = 15", "x = 5"], WR, 0, "distribution_error")
c("hn-sol-11", ["2(x + 1) + x = 16", "3x = 14"], INC)
c("hn-sol-12", ["2x - 6 = x + 6", "x = 12"], OK)
c("hn-sol-12", ["2x - 3 = x + 6", "x = 9"], WR, 0, "invalid_equation_step", ["arithmetic_slip", "dropped_term"])
c("hn-sol-12", ["2x - 6 = x + 6", "x = 0"], WR, 1, "arithmetic_slip", ["sign_error", "invalid_equation_step"])
c("hn-sol-13", ["3x^2 = 12", "x^2 = 4", "x = ±2"], OK)
c("hn-sol-13", ["3x^2 = 12", "x = ±4"], WR, 1, "arithmetic_slip", ["exponent_rule_error", "invalid_equation_step"])
c("hn-sol-14", ["x^2 - 4x = 12", "x^2 - 4x - 12 = 0", "(x - 6)(x + 2) = 0", "x = 6 or x = -2"], OK)
c("hn-sol-14", ["x = 12 or x - 4 = 12", "x = 12 or x = 16"], WR, 0, "invalid_equation_step", ["lost_solution"])

# ---- new: extra incompletes and notation variants of correct solutions
c("hn-der-03", ["d/dx(x) e^(-x) + x d/dx(e^(-x))"], INC)
c("hn-der-05", ["1/(2 sqrt(4x+1)) * d/dx(4x+1)"], INC)
c("hn-der-07", ["(d/dx(x+1)(x-2) - (x+1) d/dx(x-2))/(x-2)^2"], INC)
c("hn-der-08", ["sec(2x) tan(2x) * d/dx(2x)"], INC)
c("hn-der-10", ["d/dx(e^x) sin(2x) + e^x d/dx(sin(2x))"], INC)
c("hn-der-11", ["2cos(x) * d/dx(cos(x))"], INC)
c("hn-der-13", ["3(5x-2)^2 * d/dx(5x-2)"], INC)
c("hn-sim-02", ["4x - 4 - 6x - 15"], INC)
c("hn-sim-05", ["9x^3/(3x) - 6x^2/(3x)"], INC)
c("hn-exp-02", ["3x^2 + 15x - 2x - 10"], INC)
c("hn-exp-04", ["(x-1)(x^2 - 2x + 1)", "x^3 - 2x^2 + x - x^2 + 2x - 1"], INC)
c("hn-exp-05", ["x(2x^2 + 7x - 4)"], INC)
c("hn-exp-06", ["x^3 + 3x^2 - x^2 - 3x + 2x + 6"], INC)
c("hn-fac-02", ["(3x)^2 - 4^2"], INC)
c("hn-fac-04", ["2x(x^2 - 4)"], INC)
c("hn-fac-05", ["x^2(x - 5) + 2(x - 5)"], INC)
c("hn-sol-07", ["x = (-6 ± sqrt(36 - 16))/2"], INC)
c("hn-sol-08", ["x^3 - 9x = 0", "x(x - 3)(x + 3) = 0"], INC)
c("hn-sol-09", ["2 = (x + 1) - 1", "2 = x"], INC)
c("hn-sol-10", ["2x + 3 = x^2", "x^2 - 2x - 3 = 0", "(x - 3)(x + 1) = 0"], INC)
c("hn-sol-13", ["3x^2 = 12", "x^2 = 4"], INC)
c("hn-sol-14", ["x^2 - 4x = 12", "x^2 - 4x - 12 = 0"], INC)
c("hn-der-02", ["f'(x) = 4(x^2 + 3)^3 · 2x", "f'(x) = 8x(x^2 + 3)^3"], OK)
c("hn-der-09", ["f'(x) = 21x² + 4/x³"], OK)
c("hn-der-13", ["15(5x - 2)²"], OK)
c("hn-der-01", ["-15x^2 sin(5x^3)"], OK)
c("hn-int-04", ["5ln x + 1/x + C"], OK)
c("hn-int-06", ["(2/5)e^(5x) - sin x + C"], OK)
c("hn-int-09", ["(2/3)x^(3/2) + C"], OK)
c("hn-int-01", ["2x^4 - 2x^3 + 2x + c"], OK, note="lowercase +c: parse_math rejects it, the engine integral layer accepts it; verifier maps it to C")
c("hn-sim-04", ["(7 - x)/((x-1)(x+2))"], OK)
c("hn-exp-03", ["-2x² + 4x + 6"], OK)
c("hn-fac-01", ["(x-8)(x-3)"], OK)
c("hn-fac-04", ["2x(x+2)(x-2)"], OK)
c("hn-sol-02", ["x = -7"], OK)
c("hn-sol-06", ["x = ±5"], OK)
c("hn-sol-08", ["x = 0, x = 3, x = -3"], OK)
c("hn-sol-07", ["x = -3 + sqrt(5) or x = -3 - sqrt(5)"], OK)


def problem_for(pid):
    return BANK[pid] if pid in BANK else NEW[pid]


def build():
    rows = []
    for n, k in enumerate(CASES, 1):
        pid = k["pid"]
        p = problem_for(pid)
        row = {"id": f"h{n:03d}", "source": "bank" if pid in BANK else "new",
               "problem_type": p["type"], "steps": k["steps"],
               "expected_status": k["status"],
               "first_wrong_index": k["idx"], "error_type": k["typ"],
               "alt_types": k["alt"]}
        if pid in BANK:
            row["problem_id"] = pid
        else:
            row["problem"] = p
        if k["note"]:
            row["parser_note"] = k["note"]
        rows.append(row)
    return rows


if __name__ == "__main__":
    rows = build()
    out = HERE / "heldout_cases.jsonl"
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(rows), "cases ->", out)
    print(Counter(r["source"] for r in rows))
    print(Counter(r["expected_status"] for r in rows))
    print(Counter(r["problem_type"] for r in rows))
