"""Adversarial corpus of realistic student solutions.

Case tuple: (id, problem, steps, kind, first_error_index, diagnosis, true_answer)
  kind: "correct" | "incomplete" | "wrong"
  diagnosis: exact taxonomy type, "any" (any non-null diagnosis), or None
  true_answer: correct final line; must not leak into any hint (checked when
  it has at least 3 non-space characters).
"""
import pytest

from line_three_engine.api import check_solution, spoiler_check


def P(t, expr):
    return {"type": t, "expr": expr, "equation": None, "var": "x"}


def S(eq):
    return {"type": "solve", "expr": None, "equation": eq, "var": "x"}


def ok(cid, prob, steps):
    return (cid, prob, steps, "correct", None, None, None)


def inc(cid, prob, steps):
    return (cid, prob, steps, "incomplete", None, None, None)


def bad(cid, prob, steps, idx, diag, answer):
    return (cid, prob, steps, "wrong", idx, diag, answer)


CASES = [
    # ---------------- simplify: correct ----------------
    ok("simp-ok-collect", P("simplify", "2x + 3x - x"), ["5x - x", "4x"]),
    ok("simp-ok-power", P("simplify", "x^2 * x^3"), ["x^5"]),
    ok("simp-ok-cancel", P("simplify", "(x^2 - 1)/(x - 1)"), ["(x-1)(x+1)/(x-1)", "x+1"]),
    ok("simp-ok-pythag", P("simplify", "sin^2(x) + cos^2(x) + x"), ["1 + x"]),
    ok("simp-ok-stars", P("simplify", "(x**2)**3 / x**4"), ["x**6/x**4", "x**2"]),
    ok("simp-ok-fraction", P("simplify", "1/x + 1/x"), ["2/x"]),
    ok("simp-ok-restate", P("simplify", "3(x+2) - 2x"), ["3(x+2) - 2x", "3x + 6 - 2x", "x + 6"]),
    ok("simp-ok-exp", P("simplify", "e^(2x) * e^x"), ["e^(3x)"]),
    ok("simp-ok-ln", P("simplify", "2 ln x + ln x"), ["3 ln x"]),
    ok("simp-ok-spaces", P("simplify", "2 * x  +  x"), ["  3   x "]),
    ok("simp-ok-signs", P("simplify", "-(x-3) + 2x"), ["-x + 3 + 2x", "x + 3"]),
    inc("simp-inc-uncollected", P("simplify", "2x + 3x - x"), ["5x - x"]),
    # ---------------- simplify: wrong ----------------
    bad("simp-bad-distrib", P("simplify", "3(x+2) - 2x"), ["3x + 2 - 2x", "x + 2"], 0, "distribution_error", "x + 6"),
    bad("simp-bad-exponent", P("simplify", "x^2 * x^3"), ["x^6"], 0, "exponent_rule_error", "x^5"),
    bad("simp-bad-fraction", P("simplify", "1/x + 1/(x+1)"), ["2/(2x+1)"], 0, "fraction_error", "(2x+1)/(x(x+1))"),
    bad("simp-bad-late-arith", P("simplify", "2x + 3x - x"), ["5x - x", "3x"], 1, "any", "4x"),
    bad("simp-bad-sign", P("simplify", "-(x-3) + 2x"), ["-x - 3 + 2x", "x - 3"], 0, "sign_error", "x + 3"),
    bad("simp-bad-arith", P("simplify", "2*7 + x"), ["12 + x"], 0, "arithmetic_slip", "14 + x"),
    bad("simp-bad-square", P("simplify", "(x+1)^2 - x^2"), ["x^2 + 1 - x^2", "1"], 0, "any", "2x + 1"),
    bad("simp-bad-dropped", P("simplify", "x^2 + 3x + 2 + x"), ["x^2 + 3x + 2"], 0, "dropped_term", "x^2 + 4x + 2"),
    bad("simp-bad-second", P("simplify", "4(x+1) - 2(x-1)"), ["4x + 4 - 2x + 2", "2x + 8"], 1, "any", "2x + 6"),
    bad("simp-bad-sign-dist", P("simplify", "4(x+1) - 2(x-1)"), ["4x + 4 - 2x - 2", "2x + 2"], 0, "any", "2x + 6"),
    # ---------------- expand: correct ----------------
    ok("exp-ok-square", P("expand", "(x+1)^2"), ["(x+1)(x+1)", "x^2 + x + x + 1", "x^2 + 2x + 1"]),
    ok("exp-ok-foil", P("expand", "(x-2)(x+3)"), ["x^2 + 3x - 2x - 6", "x^2 + x - 6"]),
    ok("exp-ok-sq-coef", P("expand", "(2x+1)^2"), ["4x^2 + 4x + 1"]),
    ok("exp-ok-cube", P("expand", "(x-1)^3"), ["x^3 - 3x^2 + 3x - 1"]),
    ok("exp-ok-triple", P("expand", "x(x+1)(x+2)"), ["x^3 + 3x^2 + 2x"]),
    ok("exp-ok-diffsq", P("expand", "(x+1)(x-1)"), ["x**2 - 1"]),
    ok("exp-ok-restate", P("expand", "(x+1)(x+2)"), ["(x+1)(x+2)", "x^2 + 2x + x + 2", "x^2 + 3x + 2"]),
    inc("exp-inc-unexpanded", P("expand", "(x+1)^2"), ["(x+1)(x+1)"]),
    inc("exp-inc-uncollected", P("expand", "(x-2)(x+3)"), ["x^2 + 3x - 2x - 6"]),
    # ---------------- expand: wrong ----------------
    bad("exp-bad-square", P("expand", "(x+3)^2"), ["x^2 + 9"], 0, "any", "x^2 + 6x + 9"),
    bad("exp-bad-foil-sign", P("expand", "(x-2)(x+3)"), ["x^2 + 3x - 2x + 6", "x^2 + x + 6"], 0, "any", "x^2 + x - 6"),
    bad("exp-bad-distrib", P("expand", "3(x+2)"), ["3x + 2"], 0, "distribution_error", "3x + 6"),
    bad("exp-bad-sq-sign", P("expand", "(x-4)^2"), ["x^2 - 8x - 16"], 0, "any", "x^2 - 8x + 16"),
    bad("exp-bad-late", P("expand", "2(x-1)(x+1)"), ["2(x^2 - 1)", "2x^2 - 1"], 1, "distribution_error", "2x^2 - 2"),
    # ---------------- factor: correct ----------------
    ok("fac-ok-quad", P("factor", "x^2 - 5x + 6"), ["(x-2)(x-3)"]),
    ok("fac-ok-diffsq", P("factor", "x^2 - 9"), ["(x-3)(x+3)"]),
    ok("fac-ok-common", P("factor", "2x^2 + 8x"), ["2x(x+4)"]),
    ok("fac-ok-cubic", P("factor", "x^3 - x"), ["x(x^2-1)", "x(x-1)(x+1)"]),
    ok("fac-ok-perfect", P("factor", "x^2 + 2x + 1"), ["(x+1)^2"]),
    ok("fac-ok-order", P("factor", "x^2 - 5x + 6"), ["(x - 3)(x - 2)"]),
    ok("fac-ok-restate", P("factor", "x^2 - 5x + 6"), ["x^2 - 5x + 6", "x^2 - 2x - 3x + 6", "x(x-2) - 3(x-2)", "(x-2)(x-3)"]),
    inc("fac-inc-partial", P("factor", "x^3 - x"), ["x(x^2 - 1)"]),
    # ---------------- factor: wrong ----------------
    bad("fac-bad-signs", P("factor", "x^2 - 5x + 6"), ["(x+2)(x+3)"], 0, "any", "(x-2)(x-3)"),
    bad("fac-bad-square", P("factor", "x^2 - 9"), ["(x-3)^2"], 0, "any", "(x-3)(x+3)"),
    bad("fac-bad-pair", P("factor", "x^2 + 5x + 6"), ["(x+1)(x+6)"], 0, "any", "(x+2)(x+3)"),
    bad("fac-bad-late", P("factor", "x^3 - x"), ["x(x^2 - 1)", "x(x-1)^2"], 1, "any", "x(x-1)(x+1)"),
    bad("fac-bad-common", P("factor", "2x^2 + 8x"), ["2x(x+8)"], 0, "any", "2x(x+4)"),
    # ---------------- derivative: correct ----------------
    ok("der-ok-power", P("derivative", "x^3"), ["3x^2"]),
    ok("der-ok-stars", P("derivative", "x^3"), ["3*x**2"]),
    ok("der-ok-chain", P("derivative", "sin(3x)"), ["cos(3x) * d/dx(3x)", "cos(3x) * 3", "3cos(3x)"]),
    ok("der-ok-sinx", P("derivative", "sin x"), ["cos x"]),
    ok("der-ok-sin2", P("derivative", "sin^2(x)"), ["2 sin(x) cos(x)"]),
    ok("der-ok-exp", P("derivative", "e^(2x)"), ["2e^(2x)"]),
    ok("der-ok-lnx", P("derivative", "ln x"), ["1/x"]),
    ok("der-ok-ln3x", P("derivative", "ln(3x)"), ["1/x"]),
    ok("der-ok-product-setup", P("derivative", "x sin x"), ["d/dx(x) sin x + x d/dx(sin x)", "sin x + x cos x"]),
    ok("der-ok-product-exp", P("derivative", "x^2 e^x"), ["d/dx(x^2) e^x + x^2 d/dx(e^x)", "2x e^x + x^2 e^x", "x e^x (2 + x)"]),
    ok("der-ok-quotient", P("derivative", "x/(x+1)"), ["(1*(x+1) - x*1)/(x+1)^2", "1/(x+1)^2"]),
    ok("der-ok-sqrt", P("derivative", "sqrt(x)"), ["1/(2 sqrt(x))"]),
    ok("der-ok-recip", P("derivative", "1/x"), ["-1/x^2"]),
    ok("der-ok-cos-chain", P("derivative", "cos(x^2)"), ["-sin(x^2) * 2x", "-2x sin(x^2)"]),
    ok("der-ok-tan", P("derivative", "tan x"), ["1/cos(x)^2"]),
    ok("der-ok-exp-chain", P("derivative", "e^(x^2)"), ["2x e^(x^2)"]),
    ok("der-ok-spaces", P("derivative", "x^2 + 3 x"), ["  2 x   +  3 "]),
    ok("der-ok-restate", P("derivative", "x^3"), ["x^3", "3x^2"]),
    ok("der-ok-ddx-setup", P("derivative", "x^2 + 3x"), ["d/dx(x^2) + d/dx(3x)", "2x + 3"]),
    inc("der-inc-unevaluated", P("derivative", "sin(3x)"), ["cos(3x) * d/dx(3x)"]),
    inc("der-inc-ddx-only", P("derivative", "x^2 e^x"), ["d/dx(x^2) e^x + x^2 d/dx(e^x)"]),
    # ---------------- derivative: wrong ----------------
    bad("der-bad-power-keep", P("derivative", "x^3"), ["3x^3"], 0, "power_rule_error", "3x^2"),
    bad("der-bad-power-drop", P("derivative", "x^3"), ["x^2"], 0, "power_rule_error", "3x^2"),
    bad("der-bad-chain", P("derivative", "sin(3x)"), ["cos(3x)"], 0, "missing_chain_rule", "3cos(3x)"),
    bad("der-bad-cos", P("derivative", "cos x"), ["sin x"], 0, "trig_derivative_error", "-sin x"),
    bad("der-bad-ln", P("derivative", "ln x"), ["1"], 0, "exp_log_error", "1/x"),
    bad("der-bad-exp", P("derivative", "e^(2x)"), ["e^(2x)"], 0, "exp_log_error", "2e^(2x)"),
    bad("der-bad-product", P("derivative", "x sin x"), ["cos x"], 0, "product_rule_error", "sin x + x cos x"),
    bad("der-bad-product2", P("derivative", "x^2 e^x"), ["2x e^x"], 0, "product_rule_error", "2x e^x + x^2 e^x"),
    bad("der-bad-product3", P("derivative", "x^2 sin x"), ["2x cos x"], 0, "product_rule_error", "2x sin x + x^2 cos x"),
    bad("der-bad-quotient", P("derivative", "x/(x+1)"), ["(x - (x+1))/(x+1)^2"], 0, "quotient_rule_error", "1/(x+1)^2"),
    bad("der-bad-late", P("derivative", "sin(3x)"), ["cos(3x) * d/dx(3x)", "cos(3x) * 3x", "3x cos(3x)"], 1, "any", "3cos(3x)"),
    bad("der-bad-chain-cos", P("derivative", "cos(x^2)"), ["-sin(x^2)"], 0, "missing_chain_rule", "-2x sin(x^2)"),
    bad("der-bad-sum", P("derivative", "x^2 + 3x"), ["2x + 3x"], 0, "any", "2x + 3"),
    bad("der-bad-sin-neg", P("derivative", "sin x"), ["-cos x"], 0, "trig_derivative_error", "cos x"),
    bad("der-bad-sqrt", P("derivative", "sqrt(x)"), ["1/sqrt(x)"], 0, "any", "1/(2 sqrt(x))"),
    bad("der-bad-recip", P("derivative", "1/x"), ["1/x^2"], 0, "any", "-1/x^2"),
    bad("der-bad-ddx-then-wrong", P("derivative", "x^2 e^x"), ["d/dx(x^2) e^x + x^2 d/dx(e^x)", "2x e^x + x^2 e^x + e^x"], 1, "any", "2x e^x + x^2 e^x"),
    # ---------------- integral: correct ----------------
    ok("int-ok-2x-C", P("integral", "2x"), ["x^2 + C"]),
    ok("int-ok-2x-noC", P("integral", "2x"), ["x^2"]),
    ok("int-ok-stars", P("integral", "2x"), ["x**2 + C"]),
    ok("int-ok-x2", P("integral", "x^2"), ["x^3/3 + C"]),
    ok("int-ok-x2-frac", P("integral", "x^2"), ["(1/3) x^3"]),
    ok("int-ok-cos", P("integral", "cos x"), ["sin x + C"]),
    ok("int-ok-recip", P("integral", "1/x"), ["ln x + C"]),
    ok("int-ok-recip-abs", P("integral", "1/x"), ["ln(abs(x)) + C"]),
    ok("int-ok-exp2x", P("integral", "e^(2x)"), ["e^(2x)/2 + C"]),
    ok("int-ok-sin2x", P("integral", "sin(2x)"), ["-cos(2x)/2 + C"]),
    ok("int-ok-poly", P("integral", "3x^2 + 2x"), ["x^3 + x^2 + C"]),
    ok("int-ok-parts", P("integral", "x e^x"), ["x e^x - e^x + C"]),
    ok("int-ok-subst", P("integral", "2x e^(x^2)"), ["e^(x^2) + C"]),
    ok("int-ok-termwise", P("integral", "3x^2 + 2x"), ["x^3 + x^2 + C"]),
    # ---------------- integral: wrong ----------------
    bad("int-bad-no-divide", P("integral", "x^2"), ["x^3 + C"], 0, "integration_error", "x^3/3 + C"),
    bad("int-bad-differentiated", P("integral", "x^2"), ["2x + C"], 0, "integration_error", "x^3/3 + C"),
    bad("int-bad-cos-sign", P("integral", "cos x"), ["-sin x + C"], 0, "integration_error", "sin x + C"),
    bad("int-bad-exp-chain", P("integral", "e^(2x)"), ["e^(2x) + C"], 0, "integration_error", "e^(2x)/2 + C"),
    bad("int-bad-sin-chain", P("integral", "sin(2x)"), ["-cos(2x) + C"], 0, "integration_error", "-cos(2x)/2 + C"),
    bad("int-bad-sin", P("integral", "sin x"), ["cos x + C"], 0, "integration_error", "-cos x + C"),
    bad("int-bad-poly", P("integral", "3x^2 + 2x"), ["x^3 + 2x^2 + C"], 0, "integration_error", "x^3 + x^2 + C"),
    bad("int-bad-parts", P("integral", "x e^x"), ["x e^x + e^x + C"], 0, "any", "x e^x - e^x + C"),
    bad("int-bad-recip", P("integral", "1/x"), ["1/x^2 + C"], 0, "any", "ln x + C"),
    # ---------------- solve: correct ----------------
    ok("sol-ok-or", S("x^2 - 5x + 6 = 0"), ["(x-2)(x-3) = 0", "x = 2 or x = 3"]),
    ok("sol-ok-comma-eq", S("x^2 - 5x + 6 = 0"), ["x = 2, x = 3"]),
    ok("sol-ok-comma-list", S("x^2 - 5x + 6 = 0"), ["x = 2, 3"]),
    ok("sol-ok-tight", S("x^2 - 5x + 6 = 0"), ["x=2 or x=3"]),
    ok("sol-ok-pm", S("x^2 = 9"), ["x = ±3"]),
    ok("sol-ok-plusminus-ascii", S("x^2 = 9"), ["x = +-3"]),
    ok("sol-ok-or-neg", S("x^2 = 9"), ["x = 3 or x = -3"]),
    ok("sol-ok-factored", S("x^2 = 9"), ["x^2 - 9 = 0", "(x-3)(x+3) = 0", "x = 3, x = -3"]),
    ok("sol-ok-linear", S("2x + 3 = 7"), ["2x = 4", "x = 2"]),
    ok("sol-ok-linear-direct", S("2x + 3 = 7"), ["x = 2"]),
    ok("sol-ok-restate", S("2x + 3 = 7"), ["2x + 3 = 7", "2x = 4", "x = 2"]),
    ok("sol-ok-no-solution", S("x^2 + 1 = 0"), ["no solution"]),
    ok("sol-ok-rational", S("1/(x-1) = 2"), ["1 = 2(x-1)", "x = 3/2"]),
    ok("sol-ok-rational-none", S("x/(x-2) = 2/(x-2)"), ["no solution"]),
    ok("sol-ok-radical", S("sqrt(x+2) = x"), ["x + 2 = x^2", "x^2 - x - 2 = 0", "(x-2)(x+1) = 0", "x = 2"]),
    ok("sol-ok-sqrt", S("sqrt(x) = 3"), ["x = 9"]),
    ok("sol-ok-factor-x", S("x^2 = 3x"), ["x(x - 3) = 0", "x = 0 or x = 3"]),
    ok("sol-ok-quad", S("x^2 + 2x - 3 = 0"), ["(x+3)(x-1) = 0", "x = -3 or x = 1"]),
    ok("sol-ok-zero-product", S("(x-1)(x+2) = 0"), ["x - 1 = 0 or x + 2 = 0", "x = 1 or x = -2"]),
    ok("sol-ok-abs", S("abs(x) = 3"), ["x = 3 or x = -3"]),
    ok("sol-ok-exponential", S("2^x = 8"), ["x = 3"]),
    ok("sol-ok-ln", S("ln x = 1"), ["x = e"]),
    ok("sol-ok-pm2", S("x^2 - 4 = 0"), ["x = ±2"]),
    ok("sol-ok-hole", S("(x^2-1)/(x-1) = 2"), ["no solution"]),
    ok("sol-ok-x2-4x", S("x^2 = 4x"), ["x^2 = 4x", "x = 0 or x = 4"]),
    inc("sol-inc-not-isolated", S("2x + 3 = 7"), ["2x = 4"]),
    # ---------------- solve: wrong ----------------
    bad("sol-bad-lost-divide", S("x^2 = 3x"), ["x = 3"], 0, "lost_solution", "x = 0 or x = 3"),
    bad("sol-bad-lost-sqrt", S("x^2 = 9"), ["x = 3"], 0, "lost_solution", "x = 3 or x = -3"),
    bad("sol-bad-lost-pm2", S("x^2 - 4 = 0"), ["x = 2"], 0, "lost_solution", "x = 2 or x = -2"),
    bad("sol-bad-lost-factor", S("x^2 + 2x - 3 = 0"), ["x = 1"], 0, "lost_solution", "x = -3 or x = 1"),
    bad("sol-bad-extraneous-radical", S("sqrt(x+2) = x"), ["x + 2 = x^2", "x^2 - x - 2 = 0", "x = 2 or x = -1"], 2, "extraneous_solution", "x = 2"),
    bad("sol-bad-extraneous-rational", S("x/(x-2) = 2/(x-2)"), ["x = 2"], 0, "extraneous_solution", "no solution"),
    bad("sol-bad-extraneous-hole", S("(x^2-1)/(x-1) = 2"), ["x = 1"], 0, "extraneous_solution", "no solution"),
    bad("sol-bad-distrib", S("3(x-2) = 9"), ["3x - 2 = 9", "3x = 11", "x = 11/3"], 0, "any", "x = 5"),
    bad("sol-bad-sign-move", S("2x + 3 = 7"), ["2x = 10", "x = 5"], 0, "any", "x = 2"),
    bad("sol-bad-late-arith", S("2x + 3 = 7"), ["2x = 4", "x = 4"], 1, "any", "x = 2"),
    bad("sol-bad-wrong-root", S("x^2 - 5x + 6 = 0"), ["(x-2)(x-3) = 0", "x = 2 or x = -3"], 1, "any", "x = 2 or x = 3"),
    bad("sol-bad-one-side", S("x/2 + 1 = 4"), ["x + 1 = 8", "x = 7"], 0, "invalid_equation_step", "x = 6"),
    bad("sol-bad-factor-wrong", S("x^2 - 5x + 6 = 0"), ["(x+2)(x+3) = 0", "x = -2 or x = -3"], 0, "any", "x = 2 or x = 3"),
    bad("sol-bad-exponential", S("2^x = 8"), ["x = 4"], 0, "any", "x = 3"),
]


def _norm(s):
    return "".join(str(s).lower().split())


def _id(c):
    return c[0]


@pytest.mark.parametrize("case", [c for c in CASES if c[3] in ("correct", "incomplete")], ids=_id)
def test_no_false_alarm(case):
    cid, prob, steps, kind, _, _, _ = case
    r = check_solution(prob, steps, 1)
    assert r["final_status"] == kind, (steps, r["final_status"], [s["status"] + ":" + s.get("detail", "") for s in r["steps"]])
    assert r["first_error_index"] is None
    assert all(s["status"] in ("valid", "restatement") for s in r["steps"])
    assert r["ok"] is (kind == "correct")
    if kind == "correct":
        assert r["hint"] is None


@pytest.mark.parametrize("case", [c for c in CASES if c[3] == "wrong"], ids=_id)
def test_first_error_localized(case):
    cid, prob, steps, _, idx, diag, _ = case
    r = check_solution(prob, steps, 1)
    assert r["final_status"] == "incorrect", (steps, r["final_status"])
    assert r["ok"] is False
    assert r["first_error_index"] == idx, (steps, r["first_error_index"], [s["status"] for s in r["steps"]])
    for s in r["steps"]:
        if s["index"] < idx:
            assert s["status"] in ("valid", "restatement")
        elif s["index"] == idx:
            assert s["status"] == "invalid"
        else:
            assert s["status"] == "not_checked"


@pytest.mark.parametrize("case", [c for c in CASES if c[3] == "wrong" and c[5]], ids=_id)
def test_diagnosis(case):
    cid, prob, steps, _, idx, diag, _ = case
    r = check_solution(prob, steps, 1)
    d = r["diagnosis"]
    assert d is not None, "no diagnosis"
    if diag != "any":
        assert d["type"] == diag, (steps, d["type"], d.get("explanation"))


@pytest.mark.parametrize("level", [1, 2, 3])
@pytest.mark.parametrize("case", [c for c in CASES if c[3] == "wrong"], ids=_id)
def test_hint_never_leaks(case, level):
    cid, prob, steps, _, idx, diag, answer = case
    r = check_solution(prob, steps, level)
    hint = r["hint"]
    assert isinstance(hint, str) and hint.strip(), "wrong solution must get a hint"
    sc = spoiler_check(prob, hint)
    assert sc["spoiler"] is False, (hint, sc["matches"])
    if len(_norm(answer)) >= 3:
        assert _norm(answer) not in _norm(hint), (answer, hint)
