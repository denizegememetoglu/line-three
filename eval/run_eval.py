"""Run the Line Three engine on the seeded-error benchmark and write the report.

One command does everything (regenerates eval/cases.jsonl if missing):

    eval/.venv/bin/python eval/run_eval.py            # full run
    eval/.venv/bin/python eval/run_eval.py --quick    # 100-case smoke run

Outputs in eval/results/: summary.json, report.md, predictions.jsonl,
localization.png, per_type.png, latency.png, confusion.png.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import random
import signal
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from mlib import ROOT, line_matches, target_of

EVAL = ROOT / "eval"
RES = EVAL / "results"
CASES = EVAL / "cases.jsonl"
BANK = ROOT / "data" / "problems.json"
TYPES = ["sign_error", "arithmetic_slip", "distribution_error", "exponent_rule_error", "fraction_error",
         "dropped_term", "power_rule_error", "missing_chain_rule", "product_rule_error", "quotient_rule_error",
         "trig_derivative_error", "exp_log_error", "integration_error", "invalid_equation_step", "lost_solution",
         "extraneous_solution"]
PRED_COLS = TYPES + ["unknown", "none"]
TOPIC = {"simplify": "algebra", "expand": "algebra", "factor": "algebra", "solve": "equations",
         "derivative": "derivatives", "integral": "integrals"}
LEVELS = (1, 2, 3)
SEED = 20261212
REAL = EVAL / "real_cases.jsonl"

_api = None
_bank = None


def _init(bank):
    global _api, _bank
    from line_three_engine import api
    _api, _bank = api, bank
    signal.signal(signal.SIGALRM, _alarm)


def _alarm(signum, frame):
    raise TimeoutError("check_solution took longer than 60 s")


def run_case(case: dict) -> dict:
    problem = _bank[case["problem_id"]]
    out = {"id": case["id"], "error": None}
    try:
        signal.alarm(60)
        t0 = time.perf_counter()
        res = _api.check_solution(problem, case["steps"], 1)
        out["latency_ms"] = (time.perf_counter() - t0) * 1000
        signal.alarm(0)
        out["final_status"] = res.get("final_status")
        out["first_error_index"] = res.get("first_error_index")
        diag = res.get("diagnosis") or {}
        out["pred_type"] = diag.get("type") if diag else None
        out["step_status"] = [s.get("status") for s in res.get("steps", [])]
        out["detail"] = next((s.get("detail") for s in res.get("steps", []) if s.get("status") in ("invalid", "unparseable")), "")
        out["hint"] = res.get("hint")
        out["explanation"] = diag.get("explanation") if diag else None
        spoilers = []
        hints = [res.get("hint")] if res.get("hint") else []
        if case["kind"] == "error" and LEVELS != (1,):
            for lv in LEVELS:
                if lv == 1:
                    continue
                signal.alarm(60)
                r2 = _api.check_solution(problem, case["steps"], lv)
                signal.alarm(0)
                if r2.get("hint"):
                    hints.append(r2["hint"])
        for h in hints:
            spoilers.append(bool(_api.spoiler_check(problem, h).get("spoiler")))
        out["hints_checked"] = len(hints)
        out["spoilers"] = sum(spoilers)
        out["spoiler_examples"] = [h for h, s in zip(hints, spoilers) if s][:2]
    except BaseException as exc:  # noqa: BLE001 - count any engine failure as an error
        signal.alarm(0)
        out["error"] = f"{type(exc).__name__}: {exc}"
        out.setdefault("latency_ms", None)
    return out


# ---------------------------------------------------------------- baselines
def final_answer_only(problem: dict, case: dict) -> dict:
    """Checks only whether the last line is correct; cannot localize (predicts the last line)."""
    try:
        ok = line_matches(problem, case["steps"][-1], target_of(problem))
    except Exception:
        ok = False
    return {"final_status": "correct" if ok else "incorrect",
            "first_error_index": None if ok else len(case["steps"]) - 1, "pred_type": None}


def pct(a, b):
    return (100.0 * a / b) if b else float("nan")


def percentile(xs, q):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


# ------------------------------------------------------------------ metrics
def compute(cases, preds, bank, engine):
    P = {p["id"]: p for p in preds}
    err = [c for c in cases if c["kind"] == "error"]
    cor = [c for c in cases if c["kind"] == "correct"]
    inc = [c for c in cases if c["kind"] == "incomplete"]
    m = {"engine": engine, "n_cases": len(cases), "n_error": len(err), "n_correct": len(cor), "n_incomplete": len(inc)}
    m["engine_errors"] = sum(1 for p in preds if p["error"])
    m["unparseable"] = sum(1 for p in preds if p.get("final_status") == "unparseable")

    def loc_hit(c):
        p = P[c["id"]]
        return p.get("final_status") == "incorrect" and p.get("first_error_index") == c["expected_first_error_index"]

    m["detection_acc"] = pct(sum(P[c["id"]].get("final_status") == "incorrect" for c in err), len(err))
    m["localization_acc"] = pct(sum(loc_hit(c) for c in err), len(err))
    m["diagnosis_acc"] = pct(sum(P[c["id"]].get("pred_type") == c["expected_type"] for c in err), len(err))
    m["diagnosis_acc_given_localized"] = pct(
        sum(loc_hit(c) and P[c["id"]].get("pred_type") == c["expected_type"] for c in err),
        sum(loc_hit(c) for c in err))
    m["joint_acc"] = pct(sum(loc_hit(c) and P[c["id"]].get("pred_type") == c["expected_type"] for c in err), len(err))
    m["false_alarm_rate"] = pct(sum(P[c["id"]].get("final_status") != "correct" for c in cor), len(cor))
    m["correct_accepted"] = pct(sum(P[c["id"]].get("final_status") == "correct" for c in cor), len(cor))
    m["incomplete_acc"] = pct(sum(P[c["id"]].get("final_status") == "incomplete" for c in inc), len(inc))
    hints = sum(p.get("hints_checked", 0) for p in preds)
    spo = sum(p.get("spoilers", 0) for p in preds)
    m["hints_checked"], m["spoilers"], m["spoiler_rate"] = hints, spo, pct(spo, hints)
    lat = [p["latency_ms"] for p in preds if p.get("latency_ms") is not None]
    m["latency_ms"] = {"p50": percentile(lat, 0.5), "p95": percentile(lat, 0.95), "max": max(lat) if lat else float("nan"),
                       "mean": statistics.fmean(lat) if lat else float("nan")}

    # breakdowns
    def breakdown(keyfn):
        d = defaultdict(list)
        for c in err:
            d[keyfn(c)].append(c)
        return {k: {"n": len(v), "localization_acc": pct(sum(loc_hit(c) for c in v), len(v)),
                    "diagnosis_acc": pct(sum(P[c["id"]].get("pred_type") == c["expected_type"] for c in v), len(v))}
                for k, v in sorted(d.items(), key=lambda kv: str(kv[0]))}
    m["by_topic"] = breakdown(lambda c: TOPIC[bank[c["problem_id"]]["type"]])
    m["by_style"] = breakdown(lambda c: c["style"])
    m["by_position"] = breakdown(lambda c: "first line" if c["expected_first_error_index"] == 0 else "later line")

    ops = defaultdict(list)
    for c in err:
        if c.get("operator"):
            ops[c["operator"]].append(c)
    m["by_operator"] = {k: {"label": Counter(c["expected_type"] for c in v).most_common(1)[0][0], "n": len(v),
                            "diagnosis_acc": pct(sum(P[c["id"]].get("pred_type") == c["expected_type"] for c in v), len(v))}
                        for k, v in sorted(ops.items())}

    # per-type precision / recall, confusion
    conf = {t: Counter() for t in TYPES}
    for c in err:
        pt = P[c["id"]].get("pred_type") or "none"
        conf[c["expected_type"]][pt if pt in PRED_COLS else "unknown"] += 1
    per = {}
    for t in TYPES:
        n_t = sum(conf[t].values())
        tp = conf[t][t]
        pred_t = sum(conf[o][t] for o in TYPES)
        pr, rc = pct(tp, pred_t), pct(tp, n_t)
        f1 = 2 * pr * rc / (pr + rc) if pr == pr and rc == rc and (pr + rc) > 0 else float("nan")
        per[t] = {"support": n_t, "predicted": pred_t, "precision": pr, "recall": rc, "f1": f1}
    m["per_type"] = per
    m["confusion"] = {t: dict(conf[t]) for t in TYPES}

    # baselines
    fo = {c["id"]: final_answer_only(bank[c["problem_id"]], c) for c in cases}
    m["baseline_final_answer"] = {
        "detection_acc": pct(sum(fo[c["id"]]["final_status"] == "incorrect" for c in err), len(err)),
        "localization_acc": pct(sum(fo[c["id"]]["final_status"] == "incorrect"
                                    and fo[c["id"]]["first_error_index"] == c["expected_first_error_index"] for c in err), len(err)),
        "diagnosis_acc": 0.0,
        "false_alarm_rate": pct(sum(fo[c["id"]]["final_status"] != "correct" for c in cor), len(cor)),
        "incomplete_acc": pct(sum(fo[c["id"]]["final_status"] == "incomplete" for c in inc), len(inc)),
    }
    maj = Counter(c["expected_type"] for c in err).most_common(1)[0][0]
    m["baseline_no_diagnosis"] = {
        "localization_acc": m["localization_acc"], "diagnosis_acc": 0.0,
        "majority_type": maj, "majority_type_diagnosis_acc": pct(sum(c["expected_type"] == maj for c in err), len(err)),
    }
    m["baseline_final_answer"]["by_style_localization"] = {
        s: pct(sum(fo[c["id"]]["first_error_index"] == c["expected_first_error_index"] for c in err if c["style"] == s),
               sum(1 for c in err if c["style"] == s)) for s in ("truncated", "continued")}
    return m, fo


# ------------------------------------------------------------------- report
def pick_examples(cases, P, bank):
    """Three real failures: a localization miss, a diagnosis confusion, and a false alarm / missed case."""
    err = [c for c in cases if c["kind"] == "error"]
    ex = []

    def show(label, c):
        p = P[c["id"]]
        steps = "\n".join(f"  {i}: {s}" for i, s in enumerate(c["steps"]))
        ex.append(f"**{label}** (`{c['id']}`, problem `{c['problem_id']}`, operator `{c['operator']}`)\n\n"
                  f"```\n{steps}\n```\n"
                  f"- ground truth: first error at line {c['expected_first_error_index']}, type `{c['expected_type']}`\n"
                  f"- engine said: status `{p.get('final_status')}`, first error at {p.get('first_error_index')}, "
                  f"type `{p.get('pred_type')}`" + (f", hint: \"{p.get('hint')}\"" if p.get("hint") else "") +
                  (f", error: {p['error']}" if p.get("error") else ""))

    loc_miss = [c for c in err if P[c["id"]].get("first_error_index") != c["expected_first_error_index"]]
    diag_miss = [c for c in err if P[c["id"]].get("first_error_index") == c["expected_first_error_index"]
                 and P[c["id"]].get("pred_type") != c["expected_type"]]
    other = [c for c in cases if c["kind"] == "correct" and P[c["id"]].get("final_status") != "correct"] + \
            [c for c in cases if c["kind"] == "incomplete" and P[c["id"]].get("final_status") != "incomplete"]
    rng = random.Random(7)
    for label, pool in (("Localization miss", loc_miss), ("Right line, wrong diagnosis", diag_miss),
                        ("False alarm or missed unfinished answer", other)):
        if pool:
            show(label, rng.choice(pool))
    return ex


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def f(x, d=1):
    return "n/a" if x != x else f"{x:.{d}f}"


def render_set(title, m, cases, preds, bank, level):
    """Markdown sections for one case set."""
    P = {p["id"]: p for p in preds}
    h = "#" * level
    L = []
    b = m["baseline_final_answer"]
    L.append(f"{h} {title}\n")
    L.append(f"{m['n_cases']} cases: {m['n_error']} error, {m['n_correct']} correct, {m['n_incomplete']} incomplete.\n")
    L.append(table(["Metric", "Line Three", "Final-answer-only baseline"], [
        ["Wrong solutions detected", f"{f(m['detection_acc'])}%", f"{f(b['detection_acc'])}%"],
        ["First wrong line located exactly", f"{f(m['localization_acc'])}%", f"{f(b['localization_acc'])}%"],
        ["Mistake type named correctly", f"{f(m['diagnosis_acc'])}%", "0% (cannot diagnose)"],
        ["Type correct given the line was found", f"{f(m['diagnosis_acc_given_localized'])}%", "n/a"],
        ["Line and type both correct", f"{f(m['joint_acc'])}%", "0%"],
        ["False alarms on correct solutions", f"{f(m['false_alarm_rate'])}%", f"{f(b['false_alarm_rate'])}%"],
        ["Unfinished answers recognised as incomplete", f"{f(m['incomplete_acc'])}%", f"{f(b['incomplete_acc'])}%"],
        ["Hints that leak the answer (spoiler rate)", f"{f(m['spoiler_rate'], 2)}% ({m['spoilers']} of {m['hints_checked']} hints)", "n/a"],
        ["Cases with a line the parser could not read", m["unparseable"], "n/a"],
        ["Engine exceptions", m["engine_errors"], "n/a"],
    ]) + "\n")
    nd = m["baseline_no_diagnosis"]
    L.append(f"{h}# What diagnosis adds\n")
    L.append("With diagnosis switched off Line Three keeps the same localization "
             f"({f(nd['localization_acc'])}%) but every case would read `unknown` (0% type accuracy). "
             f"Always guessing the most frequent type (`{nd['majority_type']}`) scores {f(nd['majority_type_diagnosis_acc'])}%, "
             "the chance-level reference for the diagnosis row. "
             "The final-answer-only baseline cannot localize: it points at the last line, which is right only when the "
             "mistake is on the last line" + _style_note(b) + ".\n")
    L.append(f"{h}# Breakdowns (error cases)\n")
    for name, key in (("By topic", "by_topic"), ("By solution style", "by_style"), ("By position of the mistake", "by_position")):
        L.append(f"**{name}**\n")
        L.append(table(["Group", "n", "Localization", "Diagnosis"],
                       [[k, v["n"], f"{f(v['localization_acc'])}%", f"{f(v['diagnosis_acc'])}%"] for k, v in m[key].items()]) + "\n")
    L.append(f"{h}# Per-type precision and recall\n")
    L.append(table(["Type", "Support", "Predicted", "Precision", "Recall", "F1"],
                   [[t, v["support"], v["predicted"], f"{f(v['precision'])}%", f"{f(v['recall'])}%", f(v["f1"])]
                    for t, v in m["per_type"].items()]) + "\n")
    L.append("Precision counts predictions of a type over all error cases of this set; n/a means the type was never predicted or has no support.\n")
    if m.get("by_operator"):
        L.append(f"{h}# Diagnosis by mutation operator\n")
        L.append(table(["Operator", "Label", "n", "Type correct"],
                       [[k, v["label"], v["n"], f"{f(v['diagnosis_acc'])}%"] for k, v in m["by_operator"].items()]) + "\n")
    L.append(f"{h}# Confusion matrix (rows: true type, columns: predicted)\n")
    cols = [c for c in PRED_COLS if any(m["confusion"][t].get(c) for t in TYPES)]
    L.append(table(["true \\ predicted"] + cols, [[t] + [m["confusion"][t].get(c, 0) or "" for c in cols] for t in TYPES]) + "\n")
    L.append("`none` means the engine returned no diagnosis.\n")
    conf_pairs = sorted(((m["confusion"][t].get(c, 0), t, c) for t in TYPES for c in PRED_COLS if c != t), reverse=True)
    top = [(n, t, c) for n, t, c in conf_pairs if n > 0][:6]
    if top:
        L.append("Most frequent confusions (true -> predicted): " + "; ".join(f"`{t}` -> `{c}` ({n})" for n, t, c in top) + ".\n")
    fa = [c["id"] + " (" + c["problem_id"] + ")" for c in cases if c["kind"] == "correct" and P[c["id"]].get("final_status") != "correct"]
    if fa:
        L.append("Correct solutions the engine did not accept: " + ", ".join(fa) + ".\n")
    L.append(f"{h}# Examples of failures\n")
    exs = pick_examples(cases, P, bank)
    L.extend(e + "\n" for e in exs) if exs else L.append("No failures of these kinds in this set.\n")
    return L


def write_report(sets, engine, quick):
    syn = sets[0]
    L = ["# Line Three benchmark report\n"]
    L.append(f"Engine version `{engine['version']}` (SymPy {engine['sympy']}); seed {SEED}."
             + (" **Quick smoke run (subset), do not quote these numbers.**" if quick else "") + "\n")
    if engine["version"] == "0.0.1-stub":
        L.append("> The engine is the 0.0.1 stub (it never flags an error), so these numbers only prove the pipeline works.\n")
    L.append("Two case sets are reported separately: **synthetic** (seeded by mutation operators, large, labels by construction) "
             "and **hand-written** (realistic student attempts written by hand, smaller, labels verified with SymPy). "
             "Headline claims should lean on the hand-written set for realism and on the synthetic set for breadth.\n")
    for name, m, cases, preds, bank in sets:
        L.extend(render_set(name, m, cases, preds, bank, 2))
    lat = syn[1]["latency_ms"]
    allp = [p for _, _, _, pr, _ in sets for p in pr]
    lat_all = [p["latency_ms"] for p in allp if p.get("latency_ms") is not None]
    L.append("## Latency\n")
    L.append(f"Wall-clock time of one `check_solution` call in native CPython (not Pyodide), over {len(lat_all)} calls: "
             f"p50 {f(percentile(lat_all, .5))} ms, p95 {f(percentile(lat_all, .95))} ms, max {f(max(lat_all) if lat_all else float('nan'))} ms. "
             "The contract budget is 1500 ms per check in Pyodide, which is several times slower than native, so treat these as a lower bound.\n")
    L.append("## Charts\n")
    L.append("![localization](localization.png)\n\n![per type](per_type.png)\n\n![latency](latency.png)\n\n![confusion](confusion.png)\n")
    L.append("## Threats to validity and honest caveats\n")
    L.append("- **Synthetic errors are not student errors.** Mutation operators produce clean, single-site slips. Real students make "
             "messier mistakes (several slips at once, nonstandard notation), so synthetic accuracy is an upper-bound style estimate; "
             "compare it with the hand-written set.\n"
             "- **Same author for bank, mutations, hand-written cases and engine.** There is no independent annotator. "
             "Operator rules and engine heuristics may share blind spots, so agreement can be inflated.\n"
             "- **Label ambiguity.** The same wrong line can come from different slips. Removing a term from one side of an equation "
             "is labelled `invalid_equation_step` here (an operation applied to one side only) but a diagnoser can defensibly call it "
             "`dropped_term`; likewise `x = 4 or x = -3` for `x^2 = 9` can be read as an arithmetic slip or an unbalanced step. "
             "The per-operator table shows where labels are most contestable. Sign flips are only seeded in algebra and equation lines "
             "because inside a derivative they are trig or exponent slips.\n"
             "- **Small support for some types.** `lost_solution` and `extraneous_solution` come from three bank problems in total, so "
             "their per-type numbers have wide uncertainty and should not be read as precise.\n"
             "- **Localization is easier than it looks.** Every case has exactly one seeded mistake and every earlier line is correct, "
             "so a perfect localizer is possible; multi-mistake solutions are not covered.\n"
             "- **Latency** is measured on one laptop in native CPython, not in Pyodide in a browser.\n"
             "- **Spoiler check** uses the engine's own `spoiler_check`; it measures leakage as the engine defines it, not as a "
             "human would judge it.\n")
    (RES / "report.md").write_text("\n".join(L))


# ------------------------------------------------------------------- charts
OI = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73", "verm": "#D55E00", "sky": "#56B4E9",
      "pink": "#CC79A7", "grey": "#7f7f7f"}


def _style_note(b):
    """Per-style baseline note, omitted when a set has no truncated/continued cases."""
    tr = b["by_style_localization"].get("truncated", float("nan"))
    co = b["by_style_localization"].get("continued", float("nan"))
    if tr != tr or co != co:
        return ""
    return f" ({f(tr)}% of truncated cases, {f(co)}% of cases where the student kept going from the wrong line)"


def _json_safe(o):
    """Replace NaN/inf with None so summary.json is valid JSON for browsers."""
    if isinstance(o, float):
        return o if o == o and o not in (float("inf"), float("-inf")) else None
    if isinstance(o, dict):
        return {k: _json_safe(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_json_safe(v) for v in o]
    return o


def charts(m, preds, cases, mr=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130})
    b = m["baseline_final_answer"]

    # localization
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), gridspec_kw={"width_ratios": [1.1, 1]})
    ax = axes[0]
    labels = ["Wrong solution\ndetected", "First wrong line\nlocated", "Mistake type\nnamed"]
    ms = [m["detection_acc"], m["localization_acc"], m["diagnosis_acc"]]
    bs = [b["detection_acc"], b["localization_acc"], 0.0]
    series = [("Final-answer-only (synthetic)", bs, OI["grey"]), ("Line Three, synthetic", ms, OI["blue"])]
    if mr:
        series.append(("Line Three, hand-written", [mr["detection_acc"], mr["localization_acc"], mr["diagnosis_acc"]], OI["orange"]))
    ho_file = EVAL / "heldout" / "results" / "summary.json"
    if ho_file.exists():
        try:
            ho = json.loads(ho_file.read_text())["overall"]
            series.append(("Line Three, held-out (unseen problems)",
                           [ho["detection_pct"], ho["localization_pct"], ho["diagnosis_exact_pct"]], OI["green"]))
        except Exception:
            pass
    xs = range(3)
    w = 0.8 / len(series)
    for si, (lab, vals, col) in enumerate(series):
        off = (si - (len(series) - 1) / 2) * w
        ax.bar([x + off for x in xs], vals, w, label=lab, color=col)
        for x, v in zip(xs, vals):
            ax.text(x + off, (v if v == v else 0) + 1.5, f"{f(v, 0)}", ha="center", fontsize=7)
    ax.set_xticks(list(xs), labels)
    ax.set_ylim(0, 150)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("Share of error cases (%)")
    ax.set_title("Finding and naming the first mistake")
    ax.legend(frameon=False, loc="upper center", fontsize=7, ncol=1)
    ax = axes[1]
    topics = list(m["by_topic"])
    vals = [m["by_topic"][t]["diagnosis_acc"] for t in topics]
    locs = [m["by_topic"][t]["localization_acc"] for t in topics]
    ns = [m["by_topic"][t]["n"] for t in topics]
    ax.barh(topics, [v if v == v else 0 for v in vals], color=OI["blue"])
    for i, (v, n) in enumerate(zip(vals, ns)):
        ax.text((v if v == v else 0) + 1.5, i, f"{f(v, 0)}%  (n={n})", va="center", fontsize=8)
    ax.set_xlim(0, 125)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.invert_yaxis()
    ax.set_xlabel("Mistake type named correctly (%)")
    all_loc = all(l == 100.0 for l in locs)
    ax.set_title("Mistake type by topic, synthetic set" + ("\n(first wrong line found in 100% of cases in every topic)" if all_loc else ""), fontsize=9)
    fig.tight_layout()
    fig.savefig(RES / "localization.png")
    plt.close(fig)

    # per type
    order = sorted(TYPES, key=lambda t: (m["per_type"][t]["recall"] if m["per_type"][t]["recall"] == m["per_type"][t]["recall"] else -1))
    fig, ax = plt.subplots(figsize=(7.5, 5.6))
    y = range(len(order))
    rec = [m["per_type"][t]["recall"] for t in order]
    pre = [m["per_type"][t]["precision"] for t in order]
    ax.barh([i + 0.2 for i in y], [0 if v != v else v for v in rec], 0.4, color=OI["blue"], label="Recall")
    ax.barh([i - 0.2 for i in y], [0 if v != v else v for v in pre], 0.4, color=OI["orange"], label="Precision")
    ax.set_yticks(list(y), [f"{t} (n={m['per_type'][t]['support']})" for t in order])
    for i, t in enumerate(order):
        if m["per_type"][t]["support"] == 0:
            ax.text(1, i, "no cases in this run", va="center", fontsize=7, color=OI["grey"])
    ax.set_xlim(0, 105)
    ax.set_xlabel("Percent")
    ax.set_title("Diagnosis quality per error type")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(RES / "per_type.png")
    plt.close(fig)

    # latency
    lat = [p["latency_ms"] for p in preds if p.get("latency_ms") is not None]
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    if lat:
        import numpy as np
        hi = max(lat) * 1.05 or 1
        ax.hist(lat, bins=np.linspace(0, hi, 40), color=OI["sky"], edgecolor="white")
        ax.axvline(m["latency_ms"]["p50"], color=OI["blue"], lw=1.6, label=f"p50 {f(m['latency_ms']['p50'])} ms")
        ax.axvline(m["latency_ms"]["p95"], color=OI["verm"], lw=1.6, ls="--", label=f"p95 {f(m['latency_ms']['p95'])} ms")
        ax.legend(frameon=False)
    ax.set_xlabel("check_solution latency (ms, native CPython)")
    ax.set_ylabel("Number of cases")
    ax.set_title("Latency per check")
    fig.tight_layout()
    fig.savefig(RES / "latency.png")
    plt.close(fig)

    # confusion
    import numpy as np
    cols = PRED_COLS
    mat = np.array([[m["confusion"][t].get(c, 0) for c in cols] for t in TYPES], float)
    rows = mat.sum(axis=1, keepdims=True)
    frac = np.divide(mat, rows, out=np.zeros_like(mat), where=rows > 0)
    fig, ax = plt.subplots(figsize=(8.2, 6))
    im = ax.imshow(frac, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(cols)), cols, rotation=60, ha="right")
    ax.set_yticks(range(len(TYPES)), TYPES)
    for i in range(len(TYPES)):
        for j in range(len(cols)):
            if mat[i, j]:
                ax.text(j, i, int(mat[i, j]), ha="center", va="center", fontsize=7,
                        color="white" if frac[i, j] > 0.55 else "black")
    ax.set_xlabel("Predicted type")
    ax.set_ylabel("True type")
    ax.set_title("Confusion matrix (counts, shade = row share)")
    fig.colorbar(im, ax=ax, fraction=0.04, label="Share of row")
    fig.tight_layout()
    fig.savefig(RES / "confusion.png")
    plt.close(fig)


# --------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="100 synthetic cases plus all hand-written cases")
    ap.add_argument("--regen", action="store_true", help="regenerate cases.jsonl first")
    ap.add_argument("--workers", type=int, default=2, help="worker processes (max 2 on the shared machine)")
    ap.add_argument("--levels", default="1,2,3", help="hint levels to spoiler-check on error cases")
    a = ap.parse_args()
    global LEVELS
    LEVELS = tuple(int(x) for x in a.levels.split(","))
    if a.regen or not CASES.exists():
        print("generating cases ...", flush=True)
        subprocess.run([sys.executable, str(EVAL / "generate.py")], check=True, cwd=EVAL)
    syn = [json.loads(l) for l in CASES.read_text().splitlines() if l.strip()]
    if a.quick:
        syn = sorted(random.Random(1).sample(syn, 100), key=lambda c: c["id"])
    real = [json.loads(l) for l in REAL.read_text().splitlines() if l.strip()] if REAL.exists() else []
    bank = {p["id"]: p for p in json.loads(BANK.read_text())}
    from line_three_engine import api
    engine = api.engine_info()
    RES.mkdir(exist_ok=True)
    allc = syn + real
    print(f"engine {engine['version']}; running {len(syn)} synthetic + {len(real)} hand-written cases", flush=True)
    t0 = time.perf_counter()
    with mp.Pool(min(a.workers, 2), initializer=_init, initargs=(bank,)) as pool:
        preds = []
        for i, r in enumerate(pool.imap(run_case, allc, chunksize=4), 1):
            preds.append(r)
            if i % 100 == 0:
                print(f"  {i}/{len(allc)}", flush=True)
    print(f"done in {time.perf_counter() - t0:.1f} s", flush=True)
    ps, pr = preds[:len(syn)], preds[len(syn):]
    ms, _ = compute(syn, ps, bank, engine)
    mr = compute(real, pr, bank, engine)[0] if real else None
    out = {"engine": engine, "seed": SEED, "quick": a.quick, "synthetic": ms}
    if mr:
        out["hand_written"] = mr
    (RES / "summary.json").write_text(json.dumps(_json_safe(out), indent=2, allow_nan=False, default=lambda o: None))
    with (RES / "predictions.jsonl").open("w") as fh:
        for c, p in zip(allc, preds):
            fh.write(json.dumps({**{k: c.get(k) for k in ("id", "problem_id", "kind", "expected_first_error_index", "expected_type", "operator", "style")},
                                 **{k: p.get(k) for k in ("final_status", "first_error_index", "pred_type", "latency_ms", "error", "hint", "spoilers")}}) + "\n")
    sets = [("Synthetic seeded-error benchmark", ms, syn, ps, bank)]
    if mr:
        sets.append(("Hand-written realistic attempts", mr, real, pr, bank))
    write_report(sets, engine, a.quick)
    charts(ms, ps, syn, mr)
    for name, m in (("synthetic", ms), ("hand-written", mr)):
        if not m:
            continue
        print(f"[{name}] detection {m['detection_acc']:.1f}%  localization {m['localization_acc']:.1f}%  diagnosis {m['diagnosis_acc']:.1f}%  "
              f"false alarms {m['false_alarm_rate']:.1f}%  incomplete {m['incomplete_acc']:.1f}%  spoilers {m['spoiler_rate']:.2f}%  "
              f"engine errors {m['engine_errors']}  unparseable {m['unparseable']}")
    print(f"latency p50 {ms['latency_ms']['p50']:.1f} ms  p95 {ms['latency_ms']['p95']:.1f} ms  max {ms['latency_ms']['max']:.1f} ms")
    print(f"wrote {RES}/summary.json, report.md and charts")


if __name__ == "__main__":
    main()
