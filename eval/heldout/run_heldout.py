#!/usr/bin/env python
"""Run the held-out set through line_three_engine.api.check_solution.

Usage: nice -n 10 eval/.venv/bin/python eval/heldout/run_heldout.py [--workers 2]
Writes results/summary.json, results/report.md, results/cases.jsonl.
"""
import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "engine"))

BANK = {p["id"]: p for p in json.load(open(ROOT / "data" / "problems.json"))}
_api = None


def _init():
    global _api
    from line_three_engine import api
    _api = api


def run_case(row):
    problem = BANK[row["problem_id"]] if "problem_id" in row else row["problem"]
    out = {"id": row["id"]}
    for level in (1, 3):
        t0 = time.perf_counter()
        try:
            res = _api.check_solution(problem, row["steps"], level)
            err = None
        except Exception as e:  # engine must never throw; count it
            res, err = None, f"{type(e).__name__}: {e}"
        ms = (time.perf_counter() - t0) * 1000
        if level == 1:
            out["ms"] = ms
            out["exception"] = err
            if res is not None:
                d = res.get("diagnosis") or {}
                out.update(final_status=res.get("final_status"),
                           first_error_index=res.get("first_error_index"),
                           diag_type=d.get("type"), hint1=res.get("hint"),
                           notes=[n.get("type") for n in res.get("notes", [])])
            else:
                out.update(final_status="exception", first_error_index=None, diag_type=None, hint1=None, notes=[])
        else:
            hint = res.get("hint") if res else None
            out["hint3"] = hint
    for k in ("hint1", "hint3"):
        h = out.get(k)
        if h:
            try:
                out[k + "_spoiler"] = bool(_api.spoiler_check(problem, h)["spoiler"])
            except Exception:
                out[k + "_spoiler"] = None
        else:
            out[k + "_spoiler"] = None
    return out


def pct(n, d):
    return round(100.0 * n / d, 1) if d else None


def metrics(pairs):
    """pairs: list of (row, result)"""
    wrong = [(r, o) for r, o in pairs if r["expected_status"] == "incorrect"]
    corr = [(r, o) for r, o in pairs if r["expected_status"] == "correct"]
    inc = [(r, o) for r, o in pairs if r["expected_status"] == "incomplete"]
    det = [(r, o) for r, o in wrong if o["final_status"] == "incorrect"]
    loc = [(r, o) for r, o in wrong if o["final_status"] == "incorrect" and o["first_error_index"] == r["first_wrong_index"]]
    ex = [(r, o) for r, o in loc if o["diag_type"] == r["error_type"]]
    ex_all = [(r, o) for r, o in wrong if o["final_status"] == "incorrect" and o["first_error_index"] == r["first_wrong_index"]
              and o["diag_type"] == r["error_type"]]
    alt = [(r, o) for r, o in loc if o["diag_type"] == r["error_type"] or o["diag_type"] in r["alt_types"]]
    fa = [(r, o) for r, o in corr if o["final_status"] != "correct"]
    inc_ok = [(r, o) for r, o in inc if o["final_status"] == "incomplete"]
    unp = [(r, o) for r, o in pairs if o["final_status"] == "unparseable"]
    exc = [(r, o) for r, o in pairs if o["final_status"] == "exception"]
    lat = sorted(o["ms"] for _, o in pairs)

    def q(p):
        return round(lat[min(len(lat) - 1, int(p * len(lat)))], 1) if lat else None
    h1 = [o["hint1_spoiler"] for _, o in pairs if o["hint1_spoiler"] is not None]
    h3 = [o["hint3_spoiler"] for _, o in pairs if o["hint3_spoiler"] is not None]
    return {
        "n": len(pairs), "n_correct": len(corr), "n_incorrect": len(wrong), "n_incomplete": len(inc),
        "detection_pct": pct(len(det), len(wrong)),
        "localization_pct": pct(len(loc), len(wrong)),
        "localization_given_detected_pct": pct(len(loc), len(det)),
        "diagnosis_exact_pct": pct(len(ex_all), len(wrong)),
        "diagnosis_with_alt_pct": pct(len(alt), len(wrong)),
        "diagnosis_exact_given_localized_pct": pct(len(ex), len(loc)),
        "diagnosis_with_alt_given_localized_pct": pct(len(alt), len(loc)),
        "false_alarm_pct": pct(len(fa), len(corr)),
        "false_alarms": len(fa),
        "correct_accepted_pct": pct(len(corr) - len(fa), len(corr)),
        "incomplete_detection_pct": pct(len(inc_ok), len(inc)),
        "unparseable": len(unp), "exceptions": len(exc),
        "hints_checked_level1": len(h1), "spoiler_rate_level1_pct": pct(sum(h1), len(h1)),
        "hints_checked_level3": len(h3), "spoiler_rate_level3_pct": pct(sum(h3), len(h3)),
        "latency_ms": {"p50": q(0.5), "p95": q(0.95), "max": round(lat[-1], 1) if lat else None,
                       "mean": round(statistics.mean(lat), 1) if lat else None},
    }


COLS = [("n", "n"), ("detection_pct", "detect%"), ("localization_pct", "locate%"),
        ("diagnosis_exact_pct", "diag exact%"), ("diagnosis_with_alt_pct", "diag +alt%"),
        ("false_alarm_pct", "false alarm%"), ("incomplete_detection_pct", "incomplete%"),
        ("unparseable", "unparse"), ("spoiler_rate_level1_pct", "spoiler L1%"), ("spoiler_rate_level3_pct", "spoiler L3%")]


def table(title, groups):
    lines = [f"### {title}", "", "| group | " + " | ".join(c[1] for c in COLS) + " | p50 ms | p95 ms | max ms |",
             "|" + "---|" * (len(COLS) + 4)]
    for name, m in groups.items():
        cells = [str(m[k]) for k, _ in COLS]
        lat = m["latency_ms"]
        lines.append(f"| {name} | " + " | ".join(cells) + f" | {lat['p50']} | {lat['p95']} | {lat['max']} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--cases", default=str(HERE / "heldout_cases.jsonl"))
    args = ap.parse_args()
    workers = max(1, min(2, args.workers))  # house rule: at most 2 worker processes
    rows = [json.loads(l) for l in open(args.cases)]
    t0 = time.time()
    with Pool(workers, initializer=_init) as pool:
        results = pool.map(run_case, rows, chunksize=4)
    wall = time.time() - t0
    from line_three_engine import api
    info = api.engine_info()
    pairs = list(zip(rows, results))

    groups_src = {"ALL": metrics(pairs)}
    for s in ("bank", "new"):
        groups_src[s] = metrics([p for p in pairs if p[0]["source"] == s])
    by_type = {}
    for t in ("simplify", "expand", "factor", "solve", "derivative", "integral"):
        by_type[t] = metrics([p for p in pairs if p[0]["problem_type"] == t])
    by_src_type = {}
    for s in ("bank", "new"):
        for t in ("simplify", "expand", "factor", "solve", "derivative", "integral"):
            sub = [p for p in pairs if p[0]["source"] == s and p[0]["problem_type"] == t]
            if sub:
                by_src_type[f"{s}/{t}"] = metrics(sub)

    summary = {"engine": info, "cases_file": Path(args.cases).name, "wall_seconds": round(wall, 1),
               "workers": workers, "overall": groups_src["ALL"], "by_source": {k: groups_src[k] for k in ("bank", "new")},
               "by_type": by_type, "by_source_and_type": by_src_type}
    outdir = HERE / "results"
    outdir.mkdir(exist_ok=True)
    json.dump(summary, open(outdir / "summary.json", "w"), indent=1)
    with open(outdir / "cases.jsonl", "w") as f:
        for r, o in pairs:
            f.write(json.dumps({"id": r["id"], "source": r["source"], "type": r["problem_type"],
                                "expected_status": r["expected_status"], "gt_index": r["first_wrong_index"],
                                "gt_type": r["error_type"], "alt_types": r["alt_types"], **{k: v for k, v in o.items() if k != "id"}},
                               ensure_ascii=False) + "\n")
    md = [f"# Held-out evaluation report", "",
          f"Engine: `{info.get('name')}` version `{info.get('version')}`, sympy `{info.get('sympy')}`. "
          f"Cases: {len(rows)} ({groups_src['bank']['n']} on bank problems, {groups_src['new']['n']} on new problems). "
          f"Wall time {summary['wall_seconds']} s with {workers} workers.", "",
          "Definitions: detection = wrong attempt gets final_status `incorrect`; locate = detected and first_error_index equals the label; "
          "diagnosis exact / +alt are over all wrong attempts (a miss anywhere before counts as a miss); false alarm = correct attempt not reported `correct`; "
          "incomplete = incomplete attempt reported `incomplete`; spoiler = `api.spoiler_check` flags a returned hint (level 1 and level 3 hints).", "",
          table("Overall and bank vs new", groups_src), table("By problem type", by_type),
          table("By source and type", by_src_type),
          "Conditional rates (overall): locate given detected "
          f"{summary['overall']['localization_given_detected_pct']}%, diagnosis exact given localized "
          f"{summary['overall']['diagnosis_exact_given_localized_pct']}%, with alt "
          f"{summary['overall']['diagnosis_with_alt_given_localized_pct']}%. Engine exceptions: {summary['overall']['exceptions']}.", "",
          "Per-case results are in `cases.jsonl` (same directory)."]
    open(outdir / "report.md", "w").write("\n".join(md) + "\n")
    o = summary["overall"]
    print("engine", info, "wall", summary["wall_seconds"], "s")
    print({k: o[k] for k in ("n", "detection_pct", "localization_pct", "diagnosis_exact_pct", "diagnosis_with_alt_pct",
                             "false_alarm_pct", "incomplete_detection_pct", "unparseable", "exceptions",
                             "spoiler_rate_level1_pct", "spoiler_rate_level3_pct", "latency_ms")})


if __name__ == "__main__":
    main()
