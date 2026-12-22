"""Builds data/problems.json from the compact table below.

Run: eval/.venv/bin/python eval/build_bank.py   (then eval/validate_bank.py)
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "problems.json"

# (id, topic, type, title, prompt, expr, equation, difficulty, steps, skills)
P = []


def add(id, topic, typ, title, prompt, expr, equation, diff, steps, skills):
    P.append({
        "id": id, "topic": topic, "type": typ, "title": title, "prompt": prompt,
        "expr": expr, "equation": equation, "var": "x", "difficulty": diff,
        "reference_steps": steps, "answer": steps[-1], "skills": skills,
    })


# ---------------------------------------------------------------- algebra
add("alg-simplify-01", "algebra", "simplify", "Cancel a common factor",
    "Simplify (x^2 - 9)/(x - 3)", "(x^2 - 9)/(x - 3)", None, 1,
    ["(x - 3)(x + 3)/(x - 3)", "x + 3"], ["difference of squares", "cancelling"])
add("alg-simplify-02", "algebra", "simplify", "Combine like terms",
    "Simplify 2x + 3x - x + 4", "2x + 3x - x + 4", None, 1,
    ["5x - x + 4", "4x + 4"], ["like terms"])
add("alg-simplify-03", "algebra", "simplify", "Product and quotient of powers",
    "Simplify x^2 * x^3 / x^4", "x^2 * x^3 / x^4", None, 2,
    ["x^5 / x^4", "x"], ["exponent rules"])
add("alg-simplify-04", "algebra", "simplify", "Add two fractions",
    "Write 1/x + 1/(x+1) as a single fraction", "1/x + 1/(x+1)", None, 2,
    ["(x+1)/(x(x+1)) + x/(x(x+1))", "(2x+1)/(x(x+1))"], ["fractions", "common denominator"])
add("alg-simplify-05", "algebra", "simplify", "Distribute with a minus sign",
    "Simplify 3(x + 2) - 2(x - 1)", "3(x + 2) - 2(x - 1)", None, 2,
    ["3x + 6 - 2x + 2", "x + 8"], ["distribution", "signs"])
add("alg-simplify-06", "algebra", "simplify", "Divide a polynomial by a monomial",
    "Simplify (4x^3 - 2x^2)/(2x)", "(4x^3 - 2x^2)/(2x)", None, 2,
    ["4x^3/(2x) - 2x^2/(2x)", "2x^2 - x"], ["fractions", "exponent rules"])

add("alg-expand-01", "algebra", "expand", "Expand a product with a constant",
    "Expand 3(x + 2)(x - 1)", "3(x + 2)(x - 1)", None, 2,
    ["3(x^2 + x - 2)", "3x^2 + 3x - 6"], ["FOIL", "distribution"])
add("alg-expand-02", "algebra", "expand", "Square of a binomial",
    "Expand (x + 3)^2", "(x + 3)^2", None, 1,
    ["(x + 3)(x + 3)", "x^2 + 3x + 3x + 9", "x^2 + 6x + 9"], ["binomial square", "FOIL"])
add("alg-expand-03", "algebra", "expand", "Expand two binomials",
    "Expand (x - 2)(x + 5)", "(x - 2)(x + 5)", None, 1,
    ["x^2 + 5x - 2x - 10", "x^2 + 3x - 10"], ["FOIL", "signs"])
add("alg-expand-04", "algebra", "expand", "Distribute a monomial",
    "Expand 2x(x^2 - 3x + 4)", "2x(x^2 - 3x + 4)", None, 1,
    ["2x * x^2 - 2x * 3x + 2x * 4", "2x^3 - 6x^2 + 8x"], ["distribution", "exponent rules"])
add("alg-expand-05", "algebra", "expand", "Binomial times trinomial",
    "Expand (2x - 1)(x^2 + x + 3)", "(2x - 1)(x^2 + x + 3)", None, 3,
    ["2x^3 + 2x^2 + 6x - x^2 - x - 3", "2x^3 + x^2 + 5x - 3"], ["distribution", "like terms"])

add("alg-factor-01", "algebra", "factor", "Difference of squares",
    "Factor x^2 - 49", "x^2 - 49", None, 1,
    ["x^2 - 7^2", "(x - 7)(x + 7)"], ["difference of squares"])
add("alg-factor-02", "algebra", "factor", "Difference of squares with a coefficient",
    "Factor 4x^2 - 25", "4x^2 - 25", None, 2,
    ["(2x)^2 - 5^2", "(2x - 5)(2x + 5)"], ["difference of squares"])
add("alg-factor-03", "algebra", "factor", "Simple trinomial",
    "Factor x^2 + 7x + 12", "x^2 + 7x + 12", None, 1,
    ["x^2 + 3x + 4x + 12", "x(x + 3) + 4(x + 3)", "(x + 3)(x + 4)"], ["trinomials", "grouping"])
add("alg-factor-04", "algebra", "factor", "Trinomial with a leading coefficient",
    "Factor 2x^2 - 5x - 3", "2x^2 - 5x - 3", None, 3,
    ["2x^2 - 6x + x - 3", "2x(x - 3) + (x - 3)", "(2x + 1)(x - 3)"], ["trinomials", "grouping"])
add("alg-factor-05", "algebra", "factor", "Common factor first",
    "Factor 3x^2 - 12x + 9", "3x^2 - 12x + 9", None, 2,
    ["3(x^2 - 4x + 3)", "3(x - 1)(x - 3)"], ["common factor", "trinomials"])
add("alg-factor-06", "algebra", "factor", "Factor by grouping",
    "Factor x^3 + 2x^2 + 3x + 6", "x^3 + 2x^2 + 3x + 6", None, 2,
    ["x^2(x + 2) + 3(x + 2)", "(x^2 + 3)(x + 2)"], ["grouping", "common factor"])

# -------------------------------------------------------------- equations
add("eq-linear-01", "equations", "solve", "Two-step linear equation",
    "Solve 3x + 5 = 20", None, "3x + 5 = 20", 1,
    ["3x = 15", "x = 5"], ["linear equations"])
add("eq-linear-02", "equations", "solve", "Linear equation with brackets",
    "Solve 2(x - 3) = x + 4", None, "2(x - 3) = x + 4", 2,
    ["2x - 6 = x + 4", "x - 6 = 4", "x = 10"], ["linear equations", "distribution"])
add("eq-linear-03", "equations", "solve", "Linear equation with fractions",
    "Solve x/2 + x/3 = 5", None, "x/2 + x/3 = 5", 2,
    ["3x/6 + 2x/6 = 5", "5x/6 = 5", "5x = 30", "x = 6"], ["linear equations", "fractions"])
add("eq-linear-04", "equations", "solve", "Clear the denominators",
    "Solve (2x - 1)/3 = x/2 + 1", None, "(2x - 1)/3 = x/2 + 1", 3,
    ["2(2x - 1) = 3x + 6", "4x - 2 = 3x + 6", "x = 8"], ["linear equations", "fractions"])
add("eq-quad-01", "equations", "solve", "Quadratic by factoring",
    "Solve x^2 - 5x + 6 = 0", None, "x^2 - 5x + 6 = 0", 1,
    ["(x - 2)(x - 3) = 0", "x = 2 or x = 3"], ["quadratics", "factoring"])
add("eq-quad-02", "equations", "solve", "A quadratic with no constant term",
    "Solve x^2 = 5x", None, "x^2 = 5x", 2,
    ["x^2 - 5x = 0", "x(x - 5) = 0", "x = 0 or x = 5"], ["quadratics", "factoring", "zero product"])
add("eq-quad-03", "equations", "solve", "Quadratic with a leading coefficient",
    "Solve 2x^2 + 3x - 2 = 0", None, "2x^2 + 3x - 2 = 0", 2,
    ["(2x - 1)(x + 2) = 0", "x = 1/2 or x = -2"], ["quadratics", "factoring"])
add("eq-quad-04", "equations", "solve", "Quadratic formula",
    "Solve x^2 - 4x - 1 = 0 with the quadratic formula", None, "x^2 - 4x - 1 = 0", 3,
    ["x = (4 ± sqrt(16 + 4))/2", "x = (4 ± sqrt(20))/2", "x = 2 ± sqrt(5)"], ["quadratic formula", "radicals"])
add("eq-quad-05", "equations", "solve", "Solve with a square root",
    "Solve 3x^2 = 27", None, "3x^2 = 27", 1,
    ["x^2 = 9", "x = ±3"], ["quadratics", "square roots"])
add("eq-quad-06", "equations", "solve", "A cubic equation",
    "Solve x^3 = 4x", None, "x^3 = 4x", 3,
    ["x^3 - 4x = 0", "x(x - 2)(x + 2) = 0", "x = 0 or x = 2 or x = -2"], ["factoring", "zero product"])
add("eq-rational-01", "equations", "solve", "Equation with fractions in x",
    "Solve 3/(x - 2) = 1 + 1/(x - 2), x ≠ 2", None, "3/(x - 2) = 1 + 1/(x - 2)", 3,
    ["3 = (x - 2) + 1", "3 = x - 1", "x = 4"], ["rational equations", "excluded values"])
add("eq-radical-01", "equations", "solve", "Equation with a square root",
    "Solve sqrt(x + 2) = x", None, "sqrt(x + 2) = x", 3,
    ["x + 2 = x^2", "(x - 2)(x + 1) = 0", "x = 2"], ["radical equations", "extraneous solutions", "squaring"])

# ------------------------------------------------------------ derivatives
D = "derivatives"
add("deriv-power-01", D, "derivative", "Power rule term by term",
    "Differentiate f(x) = x^5 - 3x^2 + 4x", "x^5 - 3x^2 + 4x", None, 1,
    ["d/dx(x^5) - 3 d/dx(x^2) + 4 d/dx(x)", "5x^4 - 6x + 4"], ["power rule", "sum rule"])
add("deriv-power-02", D, "derivative", "Power rule with a reciprocal",
    "Differentiate f(x) = 3x^4 + 1/x", "3x^4 + 1/x", None, 2,
    ["d/dx(3x^4) + d/dx(x^(-1))", "12x^3 - x^(-2)", "12x^3 - 1/x^2"], ["power rule", "negative exponents"])
add("deriv-product-01", D, "derivative", "Product rule with sine",
    "Differentiate f(x) = x^2 sin(x)", "x^2 sin(x)", None, 2,
    ["d/dx(x^2) sin(x) + x^2 d/dx(sin(x))", "2x sin(x) + x^2 cos(x)"], ["product rule", "trig derivatives"])
add("deriv-product-02", D, "derivative", "Product rule with a logarithm",
    "Differentiate f(x) = x ln(x)", "x ln(x)", None, 2,
    ["d/dx(x) ln(x) + x d/dx(ln(x))", "ln(x) + x * 1/x", "ln(x) + 1"], ["product rule", "log derivatives"])
add("deriv-quotient-01", D, "derivative", "Quotient rule",
    "Differentiate f(x) = x/(x^2 + 1)", "x/(x^2 + 1)", None, 2,
    ["(d/dx(x)(x^2 + 1) - x d/dx(x^2 + 1))/(x^2 + 1)^2", "((x^2 + 1) - x * 2x)/(x^2 + 1)^2", "(1 - x^2)/(x^2 + 1)^2"],
    ["quotient rule"])
add("deriv-quotient-02", D, "derivative", "Quotient rule with sine",
    "Differentiate f(x) = sin(x)/x", "sin(x)/x", None, 2,
    ["(d/dx(sin(x)) x - sin(x) d/dx(x))/x^2", "(x cos(x) - sin(x))/x^2"], ["quotient rule", "trig derivatives"])
add("deriv-chain-01", D, "derivative", "Chain rule with a power",
    "Differentiate f(x) = (2x + 1)^5", "(2x + 1)^5", None, 1,
    ["5(2x + 1)^4 d/dx(2x + 1)", "5(2x + 1)^4 * 2", "10(2x + 1)^4"], ["chain rule", "power rule"])
add("deriv-chain-02", D, "derivative", "Chain rule with a trig function",
    "Differentiate f(x) = sin(3x^2)", "sin(3x^2)", None, 2,
    ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2) * 6x", "6x cos(3x^2)"], ["chain rule", "trig derivatives"])
add("deriv-chain-03", D, "derivative", "Chain rule with a logarithm",
    "Differentiate f(x) = ln(x^2 + 1)", "ln(x^2 + 1)", None, 2,
    ["1/(x^2 + 1) * d/dx(x^2 + 1)", "1/(x^2 + 1) * 2x", "2x/(x^2 + 1)"], ["chain rule", "log derivatives"])
add("deriv-exp-01", D, "derivative", "Exponential with a constant rate",
    "Differentiate f(x) = 5e^(2x)", "5e^(2x)", None, 1,
    ["5 e^(2x) d/dx(2x)", "5 e^(2x) * 2", "10e^(2x)"], ["exponential derivatives", "chain rule"])
add("deriv-trig-01", D, "derivative", "Derivative of tangent",
    "Differentiate f(x) = tan(4x)", "tan(4x)", None, 2,
    ["sec^2(4x) d/dx(4x)", "sec^2(4x) * 4", "4 sec^2(4x)"], ["trig derivatives", "chain rule"])
add("deriv-combo-01", D, "derivative", "Product rule meets the chain rule",
    "Differentiate f(x) = x^2 e^(3x)", "x^2 e^(3x)", None, 3,
    ["d/dx(x^2) e^(3x) + x^2 d/dx(e^(3x))", "2x e^(3x) + x^2 * 3e^(3x)", "2x e^(3x) + 3x^2 e^(3x)"],
    ["product rule", "chain rule", "exponential derivatives"])
add("deriv-combo-02", D, "derivative", "Product rule with two trig functions",
    "Differentiate f(x) = sin(x) cos(2x)", "sin(x) cos(2x)", None, 3,
    ["d/dx(sin(x)) cos(2x) + sin(x) d/dx(cos(2x))", "cos(x) cos(2x) + sin(x) * (-sin(2x)) * 2",
     "cos(x) cos(2x) - 2 sin(x) sin(2x)"], ["product rule", "chain rule", "trig derivatives"])

# --------------------------------------------------------------- integrals
I = "integrals"
add("int-power-01", I, "integral", "Power rule term by term",
    "Find the integral of 6x^2 - 4x + 5 dx", "6x^2 - 4x + 5", None, 1,
    ["6 x^3/3 - 4 x^2/2 + 5x + C", "2x^3 - 2x^2 + 5x + C"], ["power rule", "sum rule"])
add("int-power-02", I, "integral", "Power rule with a negative exponent",
    "Find the integral of x^3 + 1/x^2 dx", "x^3 + 1/x^2", None, 2,
    ["x^4/4 + x^(-1)/(-1) + C", "x^4/4 - 1/x + C"], ["power rule", "negative exponents"])
add("int-usub-01", I, "integral", "Substitution with cosine",
    "Find the integral of 2x cos(x^2) dx", "2x cos(x^2)", None, 2,
    ["sin(x^2) + C"], ["u-substitution", "trig integrals"])
add("int-usub-02", I, "integral", "Substitution with a power",
    "Find the integral of x(x^2 + 1)^3 dx", "x(x^2 + 1)^3", None, 3,
    ["(1/2) (x^2 + 1)^4/4 + C", "(x^2 + 1)^4/8 + C"], ["u-substitution", "power rule"])
add("int-exp-01", I, "integral", "Exponential with a constant rate",
    "Find the integral of 4e^(3x) dx", "4e^(3x)", None, 2,
    ["4 * (1/3) e^(3x) + C", "4e^(3x)/3 + C"], ["exponential integrals"])
add("int-log-01", I, "integral", "Integral of 1/x",
    "Find the integral of 3/x + 2x dx, for x > 0", "3/x + 2x", None, 2,
    ["3 ln(x) + 2 x^2/2 + C", "3 ln(x) + x^2 + C"], ["log integrals", "power rule"])
add("int-trig-01", I, "integral", "Sine and cosine",
    "Find the integral of sin(x) - 2cos(x) dx", "sin(x) - 2cos(x)", None, 1,
    ["-cos(x) - 2 sin(x) + C"], ["trig integrals"])
# the single-line integrals above are the only ones shorter than 2 lines


if __name__ == "__main__":
    OUT.write_text(json.dumps(P, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {len(P)} problems to {OUT}")
