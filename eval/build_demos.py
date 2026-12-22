"""Builds data/demo_cases.json and validates it with SymPy (independent of the engine).

Validation: every line before the mistake is a correct line for the problem,
the mistake line is not. For extraneous_solution the mistake line is the last
line: it matches the squared equation but has more roots than the original.
Run: eval/.venv/bin/python eval/build_demos.py
"""
import json
import sys
from collections import Counter

from mlib import ROOT, line_matches, sets_equal, sets_subset, solution_set, target_of

OUT = ROOT / "data" / "demo_cases.json"
BANK = {p["id"]: p for p in json.loads((ROOT / "data" / "problems.json").read_text())}

# (id, problem_id, title, steps, first_error_index, type, story)
D = [
    ("demo-chain-factor", "deriv-chain-02", "Forgot the inner derivative",
     ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2)"], 1, "missing_chain_rule",
     "Forgot to multiply by the derivative of the inside, 3x^2."),
    ("demo-chain-power", "deriv-chain-02", "Power rule slip on the inner function",
     ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2) * 3x", "3x cos(3x^2)"], 1, "power_rule_error",
     "Differentiated 3x^2 as 3x, forgetting to bring the 2 down."),
    ("demo-chain-power5", "deriv-chain-01", "Chain rule left out",
     ["5(2x + 1)^4"], 0, "missing_chain_rule",
     "Used the power rule on the outside and stopped, skipping the inner 2x + 1."),
    ("demo-product-prime", "deriv-product-01", "Product rule as f' times g'",
     ["d/dx(x^2) d/dx(sin(x))", "2x cos(x)"], 0, "product_rule_error",
     "Differentiated both factors and multiplied the results instead of using the product rule."),
    ("demo-quotient-swap", "deriv-quotient-01", "Quotient rule numerator in the wrong order",
     ["(x d/dx(x^2 + 1) - d/dx(x)(x^2 + 1))/(x^2 + 1)^2", "(2x^2 - x^2 - 1)/(x^2 + 1)^2", "(x^2 - 1)/(x^2 + 1)^2"],
     0, "quotient_rule_error", "Wrote f g' - f' g on top instead of f' g - f g'."),
    ("demo-trig-sign", "deriv-combo-02", "Cosine derivative with the wrong sign",
     ["d/dx(sin(x)) cos(2x) + sin(x) d/dx(cos(2x))", "cos(x) cos(2x) + sin(x) * sin(2x) * 2",
      "cos(x) cos(2x) + 2 sin(x) sin(2x)"], 1, "trig_derivative_error",
     "Wrote the derivative of cos(2x) as +sin(2x) instead of -sin(2x)."),
    ("demo-exp-coefficient", "deriv-exp-01", "Exponential rate dropped",
     ["5 e^(2x)"], 0, "exp_log_error",
     "Said e^(2x) is its own derivative and forgot the factor 2 from the exponent."),
    ("demo-ln-one", "deriv-product-02", "Derivative of ln(x) written as 1",
     ["d/dx(x) ln(x) + x d/dx(ln(x))", "ln(x) + x * 1", "ln(x) + x"], 1, "exp_log_error",
     "Took the derivative of ln(x) to be 1 instead of 1/x."),
    ("demo-power-exponent", "deriv-power-01", "Exponent not lowered",
     ["d/dx(x^5) - 3 d/dx(x^2) + 4 d/dx(x)", "5x^5 - 6x + 4"], 1, "power_rule_error",
     "Multiplied by the exponent but forgot to subtract 1 from it."),
    ("demo-power-dropped", "deriv-power-01", "A term vanished",
     ["d/dx(x^5) - 3 d/dx(x^2) + 4 d/dx(x)", "5x^4 - 6x"], 1, "dropped_term",
     "The derivative of 4x went missing, so the +4 never made it to the answer."),
    ("demo-integral-usub", "int-usub-01", "Integrated only the cosine",
     ["2x sin(x^2) + C"], 0, "integration_error",
     "Integrated cos(x^2) but left the 2x outside, ignoring the substitution."),
    ("demo-integral-exp", "int-exp-01", "Forgot to divide by the rate",
     ["4e^(3x) + C"], 0, "integration_error",
     "Integrated e^(3x) as itself and forgot to divide by 3."),
    ("demo-sign-distribute", "alg-simplify-05", "Minus sign not distributed",
     ["3x + 6 - 2x - 2", "x + 4"], 0, "sign_error",
     "The minus in front of 2(x - 1) only flipped the first term."),
    ("demo-sign-roots", "eq-quad-01", "Factors read as the wrong roots",
     ["(x - 2)(x - 3) = 0", "x = -2 or x = -3"], 1, "sign_error",
     "Read the roots of (x - 2)(x - 3) = 0 as -2 and -3."),
    ("demo-arithmetic", "eq-linear-01", "Subtraction slip",
     ["3x = 15", "x = 4"], 1, "arithmetic_slip",
     "Divided 15 by 3 and got 4."),
    ("demo-distribution", "alg-expand-01", "Multiplied only the first term",
     ["3(x^2 + x - 2)", "3x^2 + x - 2"], 1, "distribution_error",
     "Multiplied the 3 into x^2 only and left the other terms alone."),
    ("demo-exponent-add", "alg-simplify-03", "Multiplied the exponents",
     ["x^6 / x^4", "x^2"], 0, "exponent_rule_error",
     "Multiplied the exponents in x^2 * x^3 instead of adding them."),
    ("demo-fraction-add", "alg-simplify-04", "Added tops and bottoms",
     ["2/(2x + 1)"], 0, "fraction_error",
     "Added numerators and denominators separately: 1/a + 1/b became 2/(a + b)."),
    ("demo-dropped-foil", "alg-expand-03", "Last term lost in FOIL",
     ["x^2 + 5x - 2x - 10", "x^2 + 3x"], 1, "dropped_term",
     "Combined the middle terms and forgot the -10."),
    ("demo-one-sided", "eq-linear-02", "Added to one side only",
     ["2x - 6 = x + 4", "x - 6 = 4", "x = 4"], 2, "invalid_equation_step",
     "Added 6 to the left side only, so the two sides are no longer equal."),
    ("demo-lost-x", "eq-quad-02", "Divided both sides by x",
     ["x^2 = 5x", "x = 5"], 1, "lost_solution",
     "Divided both sides by x and lost the solution x = 0."),
    ("demo-lost-x-cubic", "eq-quad-06", "Divided away the root at zero",
     ["x^3 = 4x", "x^2 = 4", "x = 2 or x = -2"], 1, "lost_solution",
     "Divided by x on both sides, which silently threw away x = 0."),
    ("demo-extraneous", "eq-radical-01", "Kept an extraneous root",
     ["x + 2 = x^2", "(x - 2)(x + 1) = 0", "x = 2 or x = -1"], 2, "extraneous_solution",
     "Squared both sides and never checked that x = -1 fails in the original equation."),
]

TYPES = {"sign_error", "arithmetic_slip", "distribution_error", "exponent_rule_error", "fraction_error",
         "dropped_term", "power_rule_error", "missing_chain_rule", "product_rule_error", "quotient_rule_error",
         "trig_derivative_error", "exp_log_error", "integration_error", "invalid_equation_step",
         "lost_solution", "extraneous_solution"}


def validate(case) -> list[str]:
    cid, pid, _t, steps, k, typ, story = case
    p = BANK[pid]
    errs = []
    target = target_of(p)
    squares = p["type"] == "solve" and "squaring" in p["skills"]
    for i, s in enumerate(steps[:k]):
        if not line_matches(p, s, target, allow_superset=squares):
            errs.append(f"line {i} '{s}' should be correct but is not")
    bad = steps[k]
    if typ == "extraneous_solution":
        s = solution_set(bad)
        if not (k == len(steps) - 1 and sets_subset(target, s) and not sets_equal(s, target)):
            errs.append("extraneous line must be last and have extra roots")
    elif line_matches(p, bad, target):
        errs.append(f"mistake line {k} '{bad}' is actually correct")
    if typ not in TYPES:
        errs.append(f"type {typ} not in taxonomy")
    return errs


def main() -> int:
    fails = 0
    out = []
    for c in D:
        errs = validate(c)
        if errs:
            fails += 1
            print("FAIL", c[0], errs)
        out.append({"id": c[0], "problem_id": c[1], "title": c[2], "steps": c[3],
                    "expected_first_error_index": c[4], "expected_type": c[5], "story": c[6]})
    ids = [c["id"] for c in out]
    assert len(set(ids)) == len(ids)
    missing = TYPES - {c["expected_type"] for c in out}
    if missing:
        fails += 1
        print("FAIL taxonomy types without a demo:", missing)
    print(f"{len(out)} demo cases;", dict(Counter(c["expected_type"] for c in out)))
    if fails:
        return 1
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
