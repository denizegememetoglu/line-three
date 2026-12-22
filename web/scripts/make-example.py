"""Regenerates web/src/data/example.json, puzzles.json and prompt-latex.json from the real engine.

The first screen shows a finished check before Pyodide has loaded, so the verdict is committed. Nothing in it
is written by hand: engine/tests/test_web_example.py fails when it no longer matches the engine.

Run from the repository root:  PYTHONPATH=engine python web/scripts/make-example.py
"""

import json
from pathlib import Path

from line_three_engine import api

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "web" / "src" / "data"
PROBLEM_ID = "alg-simplify-05"
# The last line is right, so a checker that only reads the answer would pass this. Line 3 is not.
LINES = ["3(x + 2) - 2(x - 1)", "3x + 6 - 2(x - 1)", "3x + 6 - 2x - 2", "x + 8"]


def marked_math(results, var):
    """LaTeX for the maths the feedback texts wrap in backticks, so it is typeset before Pyodide loads."""
    texts = [r["hint_marked"] or "" for r in results]
    texts += [r["diagnosis"]["explanation_marked"] for r in results if r["diagnosis"]]
    out = {}
    for text in texts:
        for part in text.split("`")[1::2]:
            preview = api.latex_preview(part, var)
            if preview["ok"]:
                out[part] = preview["latex"]
    return out


def build_puzzles():
    """The practice set: every demo case with two or more lines, checked ahead of time so it needs no engine."""
    bank = {p["id"]: p for p in json.loads((ROOT / "data" / "problems.json").read_text())}
    out = []
    for case in json.loads((ROOT / "data" / "demo_cases.json").read_text()):
        lines = case["steps"]
        if len(lines) < 2:
            continue
        problem = bank[case["problem_id"]]
        var = problem.get("var") or "x"
        results = [api.check_solution(problem, lines, level) for level in (1, 2, 3)]
        for result in results:
            result["elapsed_ms"] = 0
        if results[0]["final_status"] != "incorrect":
            continue
        out.append({
            "id": case["id"],
            "problem": problem,
            "lines": lines,
            "latex": [api.latex_preview(line, var)["latex"] for line in lines],
            "results": results,
            "math": marked_math(results, var),
            "table": api.value_table(problem, lines),
            "probes": [api.probe(problem, lines, i) for i in range(len(lines))],
            # only then may the screen say that the answer is right
            "lastRight": api.check_solution(problem, lines[-1:])["final_status"] == "correct",
        })
    return out


def build():
    bank = json.loads((ROOT / "data" / "problems.json").read_text())
    problem = next(p for p in bank if p["id"] == PROBLEM_ID)
    results = []
    for level in (1, 2, 3):
        result = api.check_solution(problem, LINES, level)
        result["elapsed_ms"] = 0
        results.append(result)
    var = problem.get("var") or "x"
    example = {
        "problem": problem,
        "lines": LINES,
        "previews": {line: api.latex_preview(line, var)["latex"] for line in LINES},
        "results": results,
        "table": api.value_table(problem, LINES),
        "probes": [api.probe(problem, LINES, i) for i in range(len(LINES))],
    }
    prompts = {}
    for p in bank:
        math = p.get("equation") or p.get("expr")
        preview = api.latex_preview(math, p.get("var") or "x")
        if preview["ok"]:
            prompts[f"{p.get('var') or 'x'}|{math}"] = preview["latex"]
    for math, latex in marked_math(results, var).items():
        prompts[f"{var}|{math}"] = latex
    return example, prompts


if __name__ == "__main__":
    example, prompts = build()
    for name, data in (("example.json", example), ("prompt-latex.json", prompts), ("puzzles.json", build_puzzles())):
        (OUT / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    r = example["results"][0]
    print(r["first_error_index"], r["diagnosis"]["label"], len(prompts))
