"""Step-by-step checking of a student solution."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import List, Optional

import sympy as sp

from . import equations as eqs
from . import hints as H
from . import numeric as nm
from .diagnose import GENERIC_SLIPS, Diag, algebra_diagnosis, dropped_from_sum, factor_sign_diag, make, rule_diagnosis, unknown
from .parse import ParseError, clean_line, normalize, parse_math, to_latex
from .printer import fmt
from .problem import Prob, is_finished, load_problem
from .spoiler import spoiler_check

C_SYM = sp.Symbol("C")
_FN_NAME = re.compile(r"^\s*(?:[fgyhFGY]\s*'?\s*(?:\(\s*[a-zA-Z]\s*\))?|d\s*[yf]\s*/\s*d\s*[a-z])\s*$")


@dataclass
class Line:
    text: str
    raw: sp.Basic
    ev: sp.Basic
    latex: str


_INT_PREFIX = re.compile(r"^\s*(?:∫|(?:integral\s+of|integral|int)\b)\s*(.*?)\s*\(?\bd\s*[a-z]\)?\s*=\s*(.*)$", re.I)


def _lhs_restates(pr: Prob, lhs: str) -> bool:
    """True if the text left of '=' is a function label or restates the problem."""
    if _FN_NAME.match(lhs):
        return True
    try:
        ev = parse_math(lhs, pr.var)
    except ParseError:
        return False
    if pr.type == "derivative":
        if ev == sp.Derivative(pr.expr_ev, pr.x):
            return True
        return ev.has(sp.Derivative) and nm.equal(nm.safe_doit(ev), pr.target, pr.var) is True
    if pr.type == "integral":
        return False
    return nm.equal(ev, pr.expr_ev, pr.var) is True


def strip_prefix(text: str, pr: Prob) -> str:
    """Remove labels such as ``f'(x) =``, ``dy/dx =``, ``F(x) =``, ``∫...dx =``, a leading ``=``
    and a left side that restates the problem. Raises ParseError for other equations."""
    text = clean_line(text)
    m = _INT_PREFIX.match(text) if pr.type == "integral" else None
    if m:
        text = m.group(2)
    s = normalize(text)
    if "=" not in s:
        return s
    parts = [t.strip() for t in s.split("=")]
    if not parts[0] and len(parts) > 1:
        parts = parts[1:]
    for lhs in parts[:-1]:
        if not _lhs_restates(pr, lhs):
            raise ParseError("Write each line as an expression without an equals sign, for example 2x + 1. A label like f'(x) = is fine.")
    if not parts[-1]:
        raise ParseError("There is nothing after the equals sign. Write the expression there, for example f'(x) = 2x.")
    return parts[-1]


def parse_line(text: str, pr: Prob) -> Line:
    """Parse one expression line (derivative, integral, algebra problems)."""
    s = strip_prefix(text, pr)
    integral = pr.type == "integral"
    letter = None
    if integral:
        # c, K and k all name the constant of integration (unless one of them is the variable)
        names = "".join(ch for ch in "cKk" if ch != pr.var)
        used = set(re.findall(r"(?<![A-Za-z])([CcKk])(?![A-Za-z])", s)) - {pr.var}
        if len(used) == 1 and used <= {"K", "k"}:
            letter = used.pop()
        if names:
            s = re.sub(r"(?<![A-Za-z])[%s](?![A-Za-z])" % names, "C", s)
    ev = parse_math(s, pr.var, allow_integrals=integral)
    try:
        raw = parse_math(s, pr.var, evaluate=False, allow_integrals=integral)
    except Exception:
        raw = ev
    if ev.has(sp.Integral):
        # check and diagnose the worked-out value; raw keeps the integral for display and for
        # telling that the solution is not finished yet
        try:
            done = ev.doit()
            if isinstance(done, sp.Basic):
                ev = done
        except Exception:
            pass
    try:
        lx = to_latex(raw)
    except Exception:
        lx = to_latex(ev)
    if letter:
        lx = re.sub(r"(?<![A-Za-z\\])C(?![A-Za-z])", letter, lx)
    return Line(text, raw, ev, lx)


def _is_restatement(pr: Prob, line: Line) -> bool:
    if pr.type == "solve":
        return False
    if line.raw == pr.expr_raw or line.ev == pr.expr_ev:
        return True
    if pr.type == "derivative":
        if line.ev == sp.Derivative(pr.expr_ev, pr.x):
            return True
        if not line.ev.has(sp.Derivative) and nm.equal(line.ev, pr.expr_ev, pr.var) is True:
            return True
    return False


def _fail_detail(pr: Prob, first: bool) -> str:
    if pr.type == "derivative":
        return "This line is not equal to the derivative of the original expression."
    if pr.type == "integral":
        return "Differentiating this line does not give back the integrand."
    if first:
        return "This line is not equal to the original expression."
    return "This line is not equal to the line before it."


def _step(i: int, text: str, latex: str, status: str, detail: str = "") -> dict:
    return {"index": i, "input": text, "latex": latex, "status": status, "detail": detail}


def _fix_confidence(d: Diag) -> Diag:
    return d


def _diagnose_expr(pr: Prob, line: Line, prev: Optional[Line]) -> Diag:
    x = pr.x
    t = pr.type
    ref_text = fmt(prev.ev) if prev is not None else fmt(pr.expr_ev)
    bad = nm.safe_doit(line.ev)
    if t == "derivative":
        prev_evaluated = prev is not None and not prev.ev.has(sp.Derivative)
        ad = None
        if prev_evaluated:
            ad = algebra_diagnosis(prev.raw, prev.ev, bad, x, bad_raw=line.raw)
        elif prev is not None and prev.ev != sp.Derivative(pr.expr_ev, x):
            # a half-evaluated earlier line: one of its terms missing is a dropped term, not a rule slip
            pe = nm.safe_doit(prev.ev)
            dd = dropped_from_sum(pe, bad, x)
            if dd is not None:
                return dd
        rd = rule_diagnosis("derivative", pr.expr_ev, bad, x)
        if ad is not None and rd is not None:
            return rd if ad.type in GENERIC_SLIPS else ad
        if ad is not None:
            return ad
        if rd is not None:
            return rd
        if not prev_evaluated:
            d = algebra_diagnosis(pr.target, pr.target, bad, x, bad_raw=line.raw)
            if d:
                return d
        return unknown(ref_text)
    if t == "integral":
        b0 = line.ev.subs(C_SYM, 0)
        if nm.equal(b0, pr.expr_ev, pr.var) is True:
            return make("integration_error", 0.9, fmt(pr.expr_ev), site="is-integrand")
        d = rule_diagnosis("integral", pr.expr_ev, line.ev, x)
        if d:
            return d
        s = nm.Sampler(pr.var, positive=nm.needs_positive(pr.expr_ev))
        deriv = nm.safe_diff(b0, x)
        k = nm.vec_ratio_const(s.val(deriv), s.val(pr.expr_ev))
        if k is not None and abs(k) > 1e-9 and abs(k - 1) > 1e-9:
            return make("integration_error", 0.65, fmt(pr.expr_ev), site="scale")
        d = algebra_diagnosis(pr.expr_raw, pr.expr_ev, deriv, x)
        if d and d.type in ("sign_error", "dropped_term", "arithmetic_slip"):
            if d.site == "scale":
                return make("integration_error", 0.6, d.focus, site="scale")
            site = {"sign_error": "int-sign", "dropped_term": "int-dropped"}.get(d.type, "int-arith")
            return make(d.type, 0.6, d.focus, site=site)
        if prev is not None:
            p0 = prev.ev.subs(C_SYM, 0)
            d = algebra_diagnosis(prev.raw.subs(C_SYM, 0), p0, b0, x)
            if d:
                return d
        return unknown(fmt(pr.expr_ev))
    # algebra problems
    raw = prev.raw if prev is not None else pr.expr_raw
    ev = prev.ev if prev is not None else pr.expr_ev
    d = algebra_diagnosis(raw, ev, bad, x, bad_raw=line.raw)
    if d is None:
        d = factor_sign_diag(line.raw, ev, x)
    return d or unknown(ref_text)


def _check_expression_steps(pr: Prob, steps: List[str], out: List[dict], state: dict):
    x = pr.x
    prev: Optional[Line] = None
    leading = True
    err = None
    last_line: Optional[Line] = None
    last_status = None
    for i, text in enumerate(steps):
        if err is not None:
            out.append(_step(i, text, "", "not_checked", "Fix the earlier line first."))
            continue
        if not str(text).strip():
            out.append(_step(i, text, "", "not_checked", "Empty line (ignored)."))
            continue
        try:
            line = parse_line(text, pr)
        except ParseError as exc:
            out.append(_step(i, text, "", "unparseable", str(exc)))
            err = ("unparseable", i, str(exc))
            continue
        is_last = all(not str(t).strip() for t in steps[i + 1:])
        status, detail, diag = "valid", "", None
        if pr.type == "derivative":
            b = nm.safe_doit(line.ev)
            eq_t = nm.equal(b, pr.target, pr.var)
            plain_final = is_last and not line.ev.has(sp.Derivative) and eq_t is not True
            if leading and _is_restatement(pr, line) and not plain_final and not (
                    eq_t is True and is_last and not line.ev.has(sp.Derivative)):
                status = "restatement"
            elif eq_t is not True:
                status = "invalid"
                detail = _fail_detail(pr, prev is None) if eq_t is False else \
                    "I could not confirm that this line equals the derivative."
        elif pr.type == "integral":
            b0 = line.ev.subs(C_SYM, 0)
            try:
                d = nm.safe_diff(b0, x)
                ok = nm.equal(d, pr.expr_ev, pr.var)
            except Exception:
                ok = None
            if ok is not True:
                status, detail = "invalid", _fail_detail(pr, prev is None)
                if ok is False and nm.equal(b0, pr.expr_ev, pr.var) is True:
                    detail = "This line is the integrand itself. A line here should be an antiderivative."
            elif nm.equal(b0, pr.expr_ev, pr.var) is True and not b0.has(sp.exp):
                status, detail = "invalid", "This line is the integrand itself. A line here should be an antiderivative."
        else:
            ref = prev.ev if prev is not None else pr.expr_ev
            if _is_restatement(pr, line) and leading:
                status = "restatement" if pr.type in ("expand", "factor", "simplify") and line.raw == pr.expr_raw else "valid"
            else:
                r = nm.equal(line.ev, pr.expr_ev, pr.var)
                if r is not True:
                    status = "invalid"
                    detail = _fail_detail(pr, prev is None) if r is False else \
                        "I could not confirm that this line is equal to the original."
        if status == "invalid":
            diag = _diagnose_expr(pr, line, prev)
            out.append(_step(i, text, line.latex, "invalid", detail))
            err = ("incorrect", i, diag)
            continue
        if status != "restatement":
            leading = False
        out.append(_step(i, text, line.latex, status, detail))
        prev = line if status != "restatement" or prev is None else prev
        if status == "restatement":
            prev = line
        last_line, last_status = line, status
    state["err"] = err
    state["last_line"] = last_line
    state["last_status"] = last_status


def _check_solve_steps(pr: Prob, steps: List[str], out: List[dict], state: dict):
    x = pr.x
    prev_raw, prev_ev = pr.eq_raw, pr.eq_ev
    err = None
    last: Optional[eqs.SolLine] = None
    notes = state["notes"]
    orig_set = pr.solset()
    prev_vals = None
    only_restate = True
    for i, text in enumerate(steps):
        if err is not None:
            out.append(_step(i, text, "", "not_checked", "Fix the earlier line first."))
            continue
        if not str(text).strip():
            out.append(_step(i, text, "", "not_checked", "Empty line (ignored)."))
            continue
        try:
            line = eqs.parse_solve_line(eqs.set_notation(clean_line(text), pr.var), pr.var)
        except ParseError as exc:
            out.append(_step(i, text, "", "unparseable", str(exc)))
            err = ("unparseable", i, str(exc))
            continue
        status, detail, diag, note = eqs.check_line(pr.eq_ev, orig_set, line, prev_raw, prev_ev, x,
                                                       all(not str(t).strip() for t in steps[i + 1:]), prev_vals)
        if status == "invalid":
            out.append(_step(i, text, line.latex, "invalid", detail))
            err = ("incorrect", i, diag)
            continue
        if note and note not in notes:
            if note["type"] == "unverified":
                note = {"type": "unverified", "text": f"Line {i + 1}: {note['text']}"}
            notes.append(note)
        st = "valid"
        if line.kind == "eq" and only_restate and line.eq is not None:
            f = line.eq.lhs - line.eq.rhs
            if sp.simplify(f - (pr.eq_ev.lhs - pr.eq_ev.rhs)) == 0 or line.raw_eq == pr.eq_raw:
                st = "restatement"
        if st != "restatement":
            only_restate = False
        out.append(_step(i, text, line.latex, st, detail))
        if line.kind == "eq":
            prev_raw, prev_ev = line.raw_eq, line.eq
        prev_vals = list(line.raw_values) if line.kind == "list" and line.raw_values else (prev_vals if line.kind != "eq" else None)
        last = line
    state["err"] = err
    state["last_line"] = last
    state["last_status"] = "valid"


def _result(final_status: str, steps: List[dict], first_error: Optional[int], diag: Optional[Diag],
            hint: Optional[str], level: int, notes: list) -> dict:
    """``hint`` may mark maths with backticks: ``hint_marked`` keeps them, ``hint`` drops them."""
    marked = hint
    if hint is not None and diag is not None:
        hint = hint.replace("`", "")
    return {
        "ok": final_status == "correct",
        "final_status": final_status,
        "first_error_index": first_error,
        "steps": steps,
        "diagnosis": diag.to_dict() if diag else None,
        "hint": hint,
        "hint_marked": marked,
        "hint_level": level,
        "max_hint_level": 3,
        "notes": notes,
        "elapsed_ms": 0,
    }


def _safe_hint(problem: dict, text: str, level: int) -> str:
    try:
        if spoiler_check(problem, text)["spoiler"]:
            return H.generic_hint(level)
    except Exception:
        return H.generic_hint(level)
    return text


def check_solution(problem: dict, steps: list, hint_level: int = 1) -> dict:
    t0 = time.perf_counter()
    level = H.clamp_level(hint_level)
    try:
        res = _check(problem or {}, steps or [], level)
    except Exception as exc:  # never raise to the caller
        res = _result("unparseable", [], None, None,
                      "Something went wrong while checking this solution. Try rewriting the lines in plain notation, "
                      "for example `2x^2 + 3x` or `x = 2 or x = -3`.", level,
                      [{"type": "internal_error", "text": f"{type(exc).__name__}: {exc}"}])
        res["steps"] = [_step(i, str(s), "", "unparseable" if i == 0 else "not_checked",
                              "The engine could not check this line." if i == 0 else "Fix the earlier line first.")
                        for i, s in enumerate(steps or [])]
        res["first_error_index"] = 0 if res["steps"] else None
    res["elapsed_ms"] = int(round((time.perf_counter() - t0) * 1000))
    return res


def _written(pr: Prob, text: str) -> str:
    """A line as the student wrote it, tidied: no lead words or labels, plain notation."""
    try:
        if pr.type == "solve":
            return normalize(eqs.set_notation(clean_line(text), pr.var)).strip()
        return strip_prefix(text, pr).strip()
    except Exception:
        return str(text).strip()


def _scene(pr: Prob, out: List[dict], idx: int) -> H.Scene:
    """The wrong line and what it follows from, for the words shown to the student."""
    problem_text = pr.source
    above = ""
    for step in reversed(out[:idx]):
        if step["status"] in ("valid", "restatement"):
            above = _written(pr, step["input"])
            break
    return H.Scene(pr.type, pr.var, _written(pr, out[idx]["input"]), above or problem_text, not above, problem_text)


def _check(problem: dict, steps: list, level: int) -> dict:
    steps = ["" if s is None else str(s) for s in steps]
    notes: list = []
    try:
        pr = load_problem(problem)
    except ParseError as exc:
        out = [_step(i, s, "", "not_checked", "The problem itself could not be read.") for i, s in enumerate(steps)]
        return _result("unparseable", out, None, None,
                       f"The problem could not be read. {exc}", level,
                       [{"type": "bad_problem", "text": str(exc)}])
    out: List[dict] = []
    state = {"notes": notes, "err": None, "last_line": None, "last_status": None}
    if pr.type == "solve":
        _check_solve_steps(pr, steps, out, state)
    else:
        _check_expression_steps(pr, steps, out, state)
    err = state["err"]
    if err is not None:
        kind, idx, payload = err
        if kind == "unparseable":
            hint = H.unparseable_hint(level, payload)
            return _result("unparseable", out, idx, None, _safe_hint(problem, hint, level), level, notes)
        diag: Diag = payload
        words = H.compose(problem, diag, _scene(pr, out, idx))
        diag.label, diag.explanation = words.label, words.explanation
        return _result("incorrect", out, idx, diag, words.hints[level - 1], level, notes)
    last = state["last_line"]
    if last is None or all(o["status"] in ("restatement", "not_checked") for o in out):
        reason = "restated" if (last is not None and pr.type == "derivative") else (
            "empty" if last is None else {"expand": "not_expanded", "factor": "not_factored",
                                          "simplify": "not_simplified", "solve": "not_isolated"}.get(pr.type, "empty"))
        focus = ""
        if last is not None and pr.type != "solve":
            focus = fmt(last.ev)
        hint = H.incomplete_hint(reason, level, focus)
        return _result("incomplete", out, None, None, _safe_hint(problem, hint, level), level, notes)
    if pr.type == "solve":
        if eqs.isolated(last):
            from .forms import unreduced_value
            if any(unreduced_value(v) for v in last.raw_values):
                hint = H.incomplete_hint("roots_unsimplified", level, "")
                return _result("incomplete", out, None, None, _safe_hint(problem, hint, level), level, notes)
            return _result("correct", out, None, None, None, level, notes)
        hint = H.incomplete_hint("not_isolated", level, "")
        return _result("incomplete", out, None, None, _safe_hint(problem, hint, level), level, notes)
    if pr.type == "integral":
        if last.raw.has(sp.Integral):
            left = next(iter(last.raw.atoms(sp.Integral)))
            hint = H.incomplete_hint("unevaluated_integral", level, fmt(left))
            return _result("incomplete", out, None, None, _safe_hint(problem, hint, level), level, notes)
        if C_SYM not in last.ev.free_symbols:
            notes.append({"type": "missing_constant", "text": "Remember the + C: an antiderivative is only defined up to a constant."})
        from .forms import reducible_coeffs
        if reducible_coeffs(last.raw):
            notes.append({"type": "simplify_coefficients", "text": "Correct. You can still reduce the numeric fractions in the coefficients."})
        return _result("correct", out, None, None, None, level, notes)
    done, reason, focus = is_finished(pr, last.raw, last.ev)
    if state["last_status"] == "restatement":
        done, reason, focus = False, "restated" if pr.type == "derivative" else reason or "not_simplified", fmt(last.ev)
    if done:
        return _result("correct", out, None, None, None, level, notes)
    hint = H.incomplete_hint(reason, level, focus)
    return _result("incomplete", out, None, None, _safe_hint(problem, hint, level), level, notes)
