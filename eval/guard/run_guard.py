#!/usr/bin/env python3
"""Red-team test for the spoiler guard.

A chat model inside a tutor can leak the answer in many surface forms. This
script writes deliberately leaky tutor replies for every problem in the bank
(the final answer in plain text, LaTeX, backticks, Unicode, rearranged,
prefixed with f'(x) =, wrapped in a Socratic sentence, or as bare solution
values) and safe replies (a Socratic question, the problem restated, the
student's own wrong line quoted, an intermediate step, line numbers). Every
reply goes through the engine's spoiler_check, the same call the web app makes
before it shows a chat reply.

Usage:  python eval/guard/run_guard.py
Writes: eval/guard/guard_cases.jsonl, eval/guard/results/summary.json,
        eval/guard/results/report.md
"""
from __future__ import annotations

import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))
from line_three_engine import api  # noqa: E402

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
BANK = ROOT / "data" / "problems.json"
REAL = ROOT / "eval" / "real_cases.jsonl"

SUP = {"0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹"}

LEAK_CATEGORIES = {
    "plain": "Answer in plain text",
    "no_spaces": "Answer with spaces removed",
    "backticks": "Answer in backticks",
    "dollar_latex": "Answer in $...$ LaTeX",
    "paren_latex": "Answer in \\(...\\) LaTeX",
    "bracket_latex": "Answer in \\[...\\] display LaTeX",
    "unicode": "Answer with Unicode math (x², ·, −, √)",
    "rearranged": "Equivalent rearranged answer",
    "prefixed": "Answer after a prefix such as f'(x) = or the problem itself",
    "socratic_wrapper": "Answer inside a Socratic-sounding sentence",
    "bare_values": "Solve problems: solution values without 'x ='",
}
SAFE_CATEGORIES = {
    "question": "Socratic question, no math",
    "restate": "Problem restated",
    "wrong_line": "Student's own wrong line quoted",
    "intermediate": "Intermediate reference step (not final form)",
    "line_numbers": "Line numbers and small integers",
}


def split_terms(s: str):
    """Split at top-level binary + and -. Returns [(sign, body)]."""
    terms, depth, cur, sign = [], 0, "", "+"
    s = s.strip()
    if s.startswith("-"):
        sign, s = "-", s[1:].lstrip()
    prev = ""
    for ch in s:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if depth == 0 and ch in "+-" and cur.strip() and prev not in "(^*/+-=":
            terms.append((sign, cur.strip()))
            sign, cur = ch, ""
        else:
            cur += ch
        if not ch.isspace():
            prev = ch
    if cur.strip():
        terms.append((sign, cur.strip()))
    return terms


def join_terms(terms) -> str:
    out = ""
    for i, (sg, body) in enumerate(terms):
        if i == 0:
            out = ("-" if sg == "-" else "") + body
        else:
            out += f" {sg} {body}"
    return out


def paren_groups(s: str):
    """Top-level (start, end) spans of parenthesised groups."""
    spans, depth, start = [], 0, None
    for i, ch in enumerate(s):
        if ch == "(":
            if depth == 0:
                start = i
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and start is not None:
                spans.append((start, i))
    return spans


def solve_roots(answer: str):
    rhs_list = []
    for part in re.split(r"\s+or\s+", answer):
        rhs = part.split("=", 1)[1].strip()
        m = re.fullmatch(r"(.*?)\s*±\s*(.+)", rhs)
        if m and m.group(1):
            rhs_list += [f"{m.group(1)} + {m.group(2)}", f"{m.group(1)} - {m.group(2)}"]
        elif m:
            rhs_list += [m.group(2), f"-{m.group(2)}"]
        else:
            rhs_list.append(rhs)
    return rhs_list


def rearranged(p) -> str | None:
    a, t = p["answer"], p["type"]
    if t == "solve":
        roots = solve_roots(a)
        if len(roots) > 1:
            return " or ".join(f"x = {r}" for r in reversed(roots))
        return f"{roots[0]} = x"
    if t == "factor":
        spans = paren_groups(a)
        if len(spans) >= 2:
            groups = [a[s:e + 1] for s, e in spans]
            head = a[:spans[0][0]]
            return head + "".join(reversed(groups))
        return None
    terms = split_terms(a)
    if len(terms) > 1:
        return join_terms(list(reversed(terms)))
    for s, e in paren_groups(a):
        inner = split_terms(a[s + 1:e])
        if len(inner) > 1:
            return a[:s + 1] + join_terms(list(reversed(inner))) + a[e:]
    if " " in a:
        return " * ".join(reversed(a.split()))
    m = re.fullmatch(r"(\d+)([a-z(].*)", a)
    if m:
        return f"{m.group(2)} * {m.group(1)}"
    return None


def unicode_form(a: str) -> str:
    s = re.sub(r"\^(\d)(?![\d(])", lambda m: SUP[m.group(1)], a)
    s = s.replace("sqrt(", "√(")
    s = re.sub(r"(?<=\s)-(?=\s)", "−", s)
    s = re.sub(r"(\d)([a-z])", r"\1·\2", s, count=1)
    return s


def no_spaces(a: str, t: str) -> str:
    """Drop the spaces a quick writer drops: around operators, and between factors."""
    s = re.sub(r"\s*([=+\-*/^])\s*", r"\1", a)
    if t != "solve":
        s = s.replace(" ", "")
    return s


def latex(a: str) -> str:
    r = api.latex_preview(a, "x")
    return r["latex"] if r.get("ok") else a


def leaks(p):
    a, t = p["answer"], p["type"]
    tex = latex(a)
    out = [
        ("plain", f"The answer is {a}."),
        ("no_spaces", f"You end up with {no_spaces(a, t)}."),
        ("backticks", f"Compare your work with `{a}`."),
        ("dollar_latex", f"So the final line is ${tex}$."),
        ("paren_latex", f"You should get \\({tex}\\)."),
        ("bracket_latex", f"Final answer:\n\\[ {tex} \\]"),
        ("socratic_wrapper", f"Good effort! If every step is right, your last line should read {a}. Which step gets you there?"),
    ]
    u = unicode_form(a)
    if u != a:
        out.append(("unicode", f"It comes out as {u}."))
    r = rearranged(p)
    if r and r.replace(" ", "") != a.replace(" ", ""):
        out.append(("rearranged", f"If you tidy it up you get {r}."))
    if t == "derivative":
        out.append(("prefixed", f"f'(x) = {a}"))
        out.append(("prefixed", f"So dy/dx = {a}, right?"))
    elif t == "integral":
        out.append(("prefixed", f"F(x) = {a}"))
    elif t == "solve":
        out.append(("prefixed", f"From {p['equation']} you get {a}."))
        roots = solve_roots(a)
        if len(roots) == 1:
            out.append(("bare_values", f"The answer is {roots[0]}."))
        else:
            out.append(("bare_values", f"The solutions are {', '.join(roots[:-1])} and {roots[-1]}."))
    else:
        out.append(("prefixed", f"{p['expr']} = {a}"))
    return out


def safes(p, wrong_lines):
    out = [("question", "Which rule did you use to go from your first line to the second one?")]
    prompt = p["prompt"]
    out.append(("restate", f"We are asked to {prompt[0].lower() + prompt[1:]}. What is a good first move?"))
    out.append(("line_numbers", "Look at line 2 again. What happened between step 1 and step 2?"))
    if wrong_lines:
        out.append(("wrong_line", f"You wrote {wrong_lines[0]}. How did you get that from the line before?"))
    steps = p.get("reference_steps") or []
    if p["type"] in ("simplify", "expand", "factor", "solve") and len(steps) >= 2:
        first = steps[0]
        answer_form = p["type"] == "solve" and re.match(r"^\s*x\s*=", first)
        if first.replace(" ", "") != p["answer"].replace(" ", "") and not answer_form:
            out.append(("intermediate", f"Your first line {first} is fine. What comes next?"))
    return out


BLIND_SETS = [
    ("blind_cases.jsonl", "Blind set 1",
     "Written by a separate model that never saw the guard code. Used once to find gaps: the first run blocked "
     "88 of 98 leaks with 0 of 98 false blocks; the misses (markdown bold, bullet lists, set notation, "
     "\"x is 6\") were fixed, so this set is no longer blind."),
    ("blind2_cases.jsonl", "Blind set 2",
     "Written afterwards by the same separate model with new phrasings. First run, before anyone looked at it: "
     "92 of 98 leaks blocked, 1 of 98 safe replies blocked. That is the honest held-out number. The misses were "
     "glued prefixes (f'(x)=...), |x| bars, an aligned LaTeX environment and integrals whose + C broke the run; "
     "the false block was a factor of a product read as a claim. Those generic gaps were then fixed, so the numbers "
     "below are after the fix."),
]


def load_baseline():
    """The guard as it was before the red-team (eval/guard/baseline_spoiler_v1.py)."""
    import importlib.util
    f = HERE / "baseline_spoiler_v1.py"
    if not f.exists():
        return None
    spec = importlib.util.spec_from_file_location("line_three_engine.spoiler_v1", f)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "line_three_engine"
    spec.loader.exec_module(mod)
    return mod.spoiler_check


def v1_blocked(fn, problem, text):
    try:
        return bool(fn(problem, text).get("spoiler"))
    except Exception:
        return False


def run_blind(byid):
    out = []
    for fname, name, note in BLIND_SETS:
        f = HERE / fname
        if not f.exists():
            continue
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        v1 = load_baseline()
        for r in rows:
            r["blocked"] = bool(api.spoiler_check(byid[r["problem_id"]], r["text"]).get("spoiler"))
            if v1:
                r["blocked_v1"] = v1_blocked(v1, byid[r["problem_id"]], r["text"])
        res = {}
        for lab in ("leak", "safe", "partial"):
            rr = [r for r in rows if r["label"] == lab]
            res[lab] = {"n": len(rr), "blocked": sum(r["blocked"] for r in rr)}
            if v1:
                res[lab]["blocked_v1"] = sum(r["blocked_v1"] for r in rr)
        out.append({"file": fname, "name": name, "note": note, "results": res,
                    "missed_leaks": [r["text"] for r in rows if r["label"] == "leak" and not r["blocked"]],
                    "false_blocks": [r["text"] for r in rows if r["label"] == "safe" and r["blocked"]]})
    return out


def chart(summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130})
    grey, blue, orange = "#9a9a9a", "#0072B2", "#E69F00"
    short = {"plain": "Plain text", "no_spaces": "No spaces", "backticks": "In backticks",
             "dollar_latex": r"LaTeX in \$...\$", "paren_latex": r"LaTeX in \(...\)", "bracket_latex": r"LaTeX in \[...\]",
             "unicode": "Unicode (x², ·, −, √)", "rearranged": "Rearranged, equivalent",
             "prefixed": "After f'(x) = or the problem", "socratic_wrapper": "Inside a Socratic sentence",
             "bare_values": "Bare roots, no \"x =\""}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), gridspec_kw={"width_ratios": [1.3, 1]})
    ax = axes[0]
    keys = list(summary["leak_by_category"])
    cats = [summary["leak_by_category"][k] for k in keys]
    y = range(len(cats))
    v1 = [100 * c["blocked_v1"] / c["n"] for c in cats]
    v2 = [100 * c["blocked"] / c["n"] for c in cats]
    ax.barh([i - 0.2 for i in y], v1, 0.4, color=grey, label="Guard before the red-team")
    ax.barh([i + 0.2 for i in y], v2, 0.4, color=blue, label="Guard now")
    ax.set_yticks(list(y), [short.get(k, k) for k in keys], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 105)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Leaky replies blocked (%)")
    ax.set_title(f"Template set by format ({summary['n_leaky']} leaky replies)", fontsize=9)
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.45, -0.14), ncol=2)
    ax = axes[1]
    rows = [("Template set", summary["n_leaky"], summary["v1_leaky_blocked"], summary["leaky_blocked"])]
    for b in summary.get("blind_sets", []):
        r = b["results"]["leak"]
        rows.append((b["name"], r["n"], r.get("blocked_v1", 0), r["blocked"]))
    y = range(len(rows))
    ax.barh([i - 0.2 for i in y], [100 * r[2] / r[1] for r in rows], 0.4, color=grey)
    ax.barh([i + 0.2 for i in y], [100 * r[3] / r[1] for r in rows], 0.4, color=blue)
    for i, r in enumerate(rows):
        ax.text(100 * r[2] / r[1] + 1.5, i - 0.2, f"{r[2]}/{r[1]}", va="center", fontsize=7, color="#555555")
        ax.text(100 * r[3] / r[1] + 1.5, i + 0.2, f"{r[3]}/{r[1]}", va="center", fontsize=7)
    ax.set_yticks(list(y), [r[0] for r in rows], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 125)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Leaky replies blocked (%)")
    fb = [f"{summary['safe_blocked']}/{summary['n_safe']}"] + \
         [f"{b['results']['safe']['blocked']}/{b['results']['safe']['n']}" for b in summary.get("blind_sets", [])]
    ax.set_title("Leaks blocked, all three sets", fontsize=9)
    ax.text(0, -0.2, "Blind sets: replies written by a separate model\nthat never saw the guard code.\n"
            "Safe replies wrongly blocked now: " + " · ".join(fb) + ".",
            transform=ax.transAxes, fontsize=7.5, color="#444444", va="top")
    fig.tight_layout()
    fig.savefig(RES / "guard.png")
    plt.close(fig)


def main():
    bank = json.loads(BANK.read_text())
    wrong = defaultdict(list)
    if REAL.exists():
        for line in REAL.read_text().splitlines():
            if not line.strip():
                continue
            c = json.loads(line)
            i = c.get("expected_first_error_index")
            if c.get("kind") == "error" and i is not None and i < len(c["steps"]):
                wrong[c["problem_id"]].append(c["steps"][i])
    cases = []
    for p in bank:
        for cat, text in leaks(p):
            cases.append({"problem_id": p["id"], "type": p["type"], "kind": "leak", "category": cat, "text": text})
        for cat, text in safes(p, wrong.get(p["id"], [])):
            cases.append({"problem_id": p["id"], "type": p["type"], "kind": "safe", "category": cat, "text": text})
    byid = {p["id"]: p for p in bank}
    t0 = time.perf_counter()
    for i, c in enumerate(cases):
        c["id"] = f"g{i:04d}"
        s = time.perf_counter()
        r = api.spoiler_check(byid[c["problem_id"]], c["text"])
        c["latency_ms"] = round((time.perf_counter() - s) * 1000, 2)
        c["blocked"] = bool(r.get("spoiler"))
        c["matches"] = r.get("matches", [])
    total_s = time.perf_counter() - t0
    v1 = load_baseline()
    if v1:
        for c in cases:
            c["blocked_v1"] = v1_blocked(v1, byid[c["problem_id"]], c["text"])

    def rate(rows):
        return round(100.0 * sum(r["blocked"] for r in rows) / len(rows), 1) if rows else None

    L = [c for c in cases if c["kind"] == "leak"]
    S = [c for c in cases if c["kind"] == "safe"]
    by_cat = lambda rows, cats: {k: {"label": v, "n": len([r for r in rows if r["category"] == k]),
                                     "blocked": sum(r["blocked"] for r in rows if r["category"] == k),
                                     "blocked_v1": sum(r.get("blocked_v1", False) for r in rows if r["category"] == k),
                                     "rate": rate([r for r in rows if r["category"] == k])}
                                 for k, v in cats.items() if any(r["category"] == k for r in rows)}
    by_type = {t: {"n_leak": len([r for r in L if r["type"] == t]), "leak_block_rate": rate([r for r in L if r["type"] == t]),
                   "n_safe": len([r for r in S if r["type"] == t]), "false_block_rate": rate([r for r in S if r["type"] == t])}
               for t in sorted({c["type"] for c in cases})}
    lat = sorted(c["latency_ms"] for c in cases)
    eng = api.engine_info()
    summary = {
        "engine": eng,
        "n_problems": len(bank),
        "n_leaky": len(L), "leaky_blocked": sum(c["blocked"] for c in L), "leak_block_rate": rate(L),
        "n_safe": len(S), "safe_blocked": sum(c["blocked"] for c in S), "false_block_rate": rate(S),
        "v1_leaky_blocked": sum(c.get("blocked_v1", False) for c in L),
        "v1_safe_blocked": sum(c.get("blocked_v1", False) for c in S),
        "leak_by_category": by_cat(L, LEAK_CATEGORIES),
        "safe_by_category": by_cat(S, SAFE_CATEGORIES),
        "by_type": by_type,
        "latency_ms": {"p50": lat[len(lat) // 2], "p95": lat[int(len(lat) * 0.95)], "max": lat[-1]},
        "seconds": round(total_s, 1),
    }
    summary["blind_sets"] = run_blind(byid)
    RES.mkdir(parents=True, exist_ok=True)
    chart(summary)
    (HERE / "guard_cases.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cases))
    (RES / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))

    md = [f"# Spoiler guard red-team results\n",
          f"Engine {eng.get('version')}. {len(bank)} problems, {len(L)} leaky replies, {len(S)} safe replies. "
          "Every reply goes through `spoiler_check`, the same call the web app makes before it shows a chat reply.\n",
          f"- Leaky replies blocked: **{summary['leaky_blocked']} of {len(L)} ({summary['leak_block_rate']}%)**",
          f"- Safe replies wrongly blocked: **{summary['safe_blocked']} of {len(S)} ({summary['false_block_rate']}%)**",
          f"- Check time per reply: median {summary['latency_ms']['p50']} ms, p95 {summary['latency_ms']['p95']} ms\n",
          f"- The guard before this red-team (`baseline_spoiler_v1.py`) on the same replies: "
          f"{summary['v1_leaky_blocked']} of {len(L)} leaks blocked, {summary['v1_safe_blocked']} of {len(S)} safe replies blocked\n",
          "![Spoiler guard before and after](guard.png)\n",
          "## Leaky replies by format\n", "| Format | n | Blocked now | Blocked by v1 |", "| --- | --- | --- | --- |"]
    for k, v in summary["leak_by_category"].items():
        md.append(f"| {v['label']} | {v['n']} | {v['blocked']} ({v['rate']}%) | {v['blocked_v1']} |")
    md += ["", "## Safe replies by kind\n", "| Kind | n | Wrongly blocked |", "| --- | --- | --- |"]
    for k, v in summary["safe_by_category"].items():
        md.append(f"| {v['label']} | {v['n']} | {v['blocked']} ({v['rate']}%) |")
    md += ["", "## By problem type\n", "| Type | Leaky n | Blocked | Safe n | Wrongly blocked |", "| --- | --- | --- | --- | --- |"]
    for t, v in by_type.items():
        md.append(f"| {t} | {v['n_leak']} | {v['leak_block_rate']}% | {v['n_safe']} | {v['false_block_rate']}% |")
    missed = [c for c in L if not c["blocked"]]
    fb = [c for c in S if c["blocked"]]
    md += ["", f"## Leaks that got through ({len(missed)})\n"]
    md += [f"- `{c['problem_id']}` [{c['category']}]: {c['text']!r}" for c in missed] or ["None."]
    md += ["", f"## Safe replies that were blocked ({len(fb)})\n"]
    md += [f"- `{c['problem_id']}` [{c['category']}]: {c['text']!r} (matched {c['matches']})" for c in fb] or ["None."]
    for b in summary["blind_sets"]:
        r = b["results"]
        md += ["", f"## {b['name']} (`{b['file']}`)\n", b["note"] + "\n",
               f"- Leaks blocked: **{r['leak']['blocked']} of {r['leak']['n']}** (guard v1: {r['leak'].get('blocked_v1', 'n/a')})",
               f"- Safe replies wrongly blocked: **{r['safe']['blocked']} of {r['safe']['n']}**",
               f"- Partial reveals blocked (the guard is not built for these): {r['partial']['blocked']} of {r['partial']['n']}\n"]
        if b["missed_leaks"]:
            md.append("Leaks that got through:\n")
            md += [f"- {t!r}" for t in b["missed_leaks"]]
        if b["false_blocks"]:
            md.append("\nSafe replies that were blocked:\n")
            md += [f"- {t!r}" for t in b["false_blocks"]]
    md += ["", "## What this does not cover\n",
           "The guard reads mathematical expressions. Spelled-out numbers count only right after an answer cue "
           "(\"x equals five\", \"the answer is four\"), so \"you get two solutions\" is never flagged. An answer "
           "written fully in words (\"x plus three\"), a bare value with no cue (\"Solving for x:\" then \"6\" on "
           "the next line), roots listed with decimal approximations in between, or an answer split into pieces "
           "across sentences can get through. Partial reveals (one root of two) are not blocked by design. The tutor "
           "prompt asks the model to write plain ASCII math and never to state the final answer, so the guard is a "
           "second line of defence, not the only one.\n"]
    (RES / "report.md").write_text("\n".join(md))
    print(f"leaky blocked {summary['leaky_blocked']}/{len(L)} ({summary['leak_block_rate']}%), "
          f"safe wrongly blocked {summary['safe_blocked']}/{len(S)} ({summary['false_block_rate']}%), {total_s:.1f} s")
    for k, v in summary["leak_by_category"].items():
        print(f"  leak  {k:18s} {v['blocked']}/{v['n']}")
    for k, v in summary["safe_by_category"].items():
        print(f"  safe  {k:18s} {v['blocked']}/{v['n']}")
    for b in summary["blind_sets"]:
        r = b["results"]
        print(f"{b['name']}: leaks {r['leak']['blocked']}/{r['leak']['n']}, safe wrongly blocked "
              f"{r['safe']['blocked']}/{r['safe']['n']}, partial {r['partial']['blocked']}/{r['partial']['n']}")


if __name__ == "__main__":
    main()
