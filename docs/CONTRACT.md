# Line Three: shared contract

Line Three is a browser app that checks a student's step-by-step math solution
with a computer algebra system (SymPy running in Pyodide), finds the **first
wrong line**, names the likely mistake, and gives a **Socratic hint that never
reveals the answer**. Everything below is the contract between the engine
(Python), the web app (TypeScript), the data set and the evaluation harness.
Change it only by editing this file and telling every consumer.

## Repository layout

```
engine/line_three_engine/   pure-Python package (stdlib + sympy only, must run in Pyodide)
  parse.py               canonical parser (DONE, shared by everyone, do not fork it)
  api.py                 public JSON API (functions below)
  check.py / diagnose.py / hints.py / equations.py ...  internals, engine owner decides
engine/tests/            pytest suite (engine/.venv has sympy 1.14.0 + pytest)
data/problems.json       problem bank (schema below)
data/demo_cases.json     curated wrong solutions, one or more per error type
web/                     Vite + React + TypeScript app, builds to static files
web/public/engine/       copy of engine/line_three_engine/*.py + manifest.json (generated, never hand-edited)
web/public/data/         copy of data/*.json (generated)
eval/                    seeded-error benchmark (generator, runner, results/)
docs/                    contract, architecture, write-ups
video/                   demo video pipeline and output
.swarm/progress.log      milestone log for the live progress bar
```

## Input conventions (student strings)

Plain ASCII math, one step per line. `parse.parse_math` / `parse.parse_equation`
implement these rules; nobody else should re-implement parsing.

- `^` power (`**` also works), implicit multiplication (`2x`, `x sin(x)`, `(x+1)(x-1)`).
- `sin x`, `sin^2(x)` (means `sin(x)^2`), `e^(2x)`, `ln x`, `log` = natural log, `log10`, `sqrt`, `abs`, `exp`, trig, inverse trig (`asin`/`arcsin`), hyperbolic.
- `e` = Euler's number, `pi` = π, `C` = constant of integration (reserved).
- `d/dx(...)` = unevaluated derivative w.r.t. the problem variable (nesting ok).
- Equations use a single `=`. Solution lines may list several roots: `x = 2 or x = -3`, `x = 2, x = -3`, `x = 2, -3`, `x = ±3` / `x = +-3` (equation layer expands these).
- The problem variable is `x` unless the problem says otherwise (`var`).

`parse_math(text, var="x", evaluate=True)`: use `evaluate=True` for equivalence,
`evaluate=False` to keep the written form (form checks like "is it expanded?",
faithful LaTeX of what the student typed).

## Problem schema (`data/problems.json` is a JSON array of these)

```json
{
  "id": "deriv-chain-02",
  "topic": "derivatives",
  "type": "derivative",
  "title": "Chain rule with a trig function",
  "prompt": "Differentiate f(x) = sin(3x^2)",
  "expr": "sin(3x^2)",
  "equation": null,
  "var": "x",
  "difficulty": 2,
  "reference_steps": ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2) * 6x", "6x cos(3x^2)"],
  "answer": "6x cos(3x^2)",
  "skills": ["chain rule", "trig derivatives"]
}
```

- `topic` ∈ `algebra | equations | derivatives | integrals`.
- `type` ∈ `simplify | expand | factor | solve | derivative | integral`.
- `expr` is required for every type except `solve`; `equation` (`"lhs = rhs"`) is required for `solve`.
- For `integral`, `expr` is the integrand; the answer is an antiderivative and may include `+ C`.
- `reference_steps` is a correct worked solution **excluding** the restated problem; it must pass the engine with `final_status == "correct"`.
- `difficulty` ∈ 1, 2, 3.

## Engine API (`engine/line_three_engine/api.py`)

All public functions take and return plain JSON-serialisable Python objects.
The `*_json` twins take and return JSON strings; the web worker calls only those.

```python
check_solution(problem: dict, steps: list[str], hint_level: int = 1) -> dict
check_solution_json(payload: str) -> str      # payload = {"problem": {...}, "steps": [...], "hint_level": 1}
latex_preview(text: str, var: str = "x") -> dict      # {"ok": bool, "latex": str, "error": str | None}
latex_preview_json(payload: str) -> str       # payload = {"text": "...", "var": "x"}
spoiler_check(problem: dict, text: str) -> dict       # {"spoiler": bool, "matches": [str]}
spoiler_check_json(payload: str) -> str       # payload = {"problem": {...}, "text": "..."}
probe(problem: dict, steps: list[str], index: int) -> dict   # a number check of one line, see below
value_table(problem: dict, steps: list[str]) -> dict       # every line at the same few x, see below
engine_info() -> dict                          # {"name": "line-three-engine", "version": "x.y.z", "sympy": "1.14.0"}
```

`check_solution` result:

```json
{
  "ok": false,
  "final_status": "incorrect",
  "first_error_index": 1,
  "steps": [
    {"index": 0, "input": "cos(3x^2) * d/dx(3x^2)", "latex": "...", "status": "valid", "detail": ""},
    {"index": 1, "input": "cos(3x^2) * 3x", "latex": "...", "status": "invalid", "detail": "This line is not equal to the line before it."},
    {"index": 2, "input": "3x cos(3x^2)", "latex": "...", "status": "not_checked", "detail": "Fix the earlier line first."}
  ],
  "diagnosis": {
    "type": "power_rule_error",
    "label": "Derivative of a power",
    "confidence": 0.85,
    "explanation": "For a power, the small raised number comes down in front and then drops by one.",
    "explanation_marked": "For a power, the small raised number comes down in front and then drops by one.",
    "focus": "3x^2"
  },
  "hint": "Look at what you did with 3x^2.",
  "hint_marked": "Look at what you did with `3x^2`.",
  "hint_level": 1,
  "max_hint_level": 3,
  "notes": [],
  "elapsed_ms": 42
}
```

- `final_status` ∈ `correct` (every step valid and the last step is a finished answer), `incomplete` (all steps valid but not finished: unevaluated `d/dx`, not expanded/factored when asked, variable not isolated), `incorrect` (some step invalid), `unparseable` (a line could not be read; `first_error_index` points at it).
- `steps[i].status` ∈ `valid | invalid | unparseable | not_checked | restatement` (`restatement` = the student re-typed the problem, which is fine).
- Steps after the first error get `not_checked`.
- `ok` is true only when `final_status == "correct"`.
- `notes` holds non-fatal remarks, for example `{"type": "missing_constant", "text": "Remember the + C."}`.
- `hint` is `null` when `ok` is true. For a wrong line the texts form a ladder about that line: `explanation` is the idea that slipped, level 1 says where to look, level 2 shows the rule as a tiny example with other numbers, level 3 asks about the exact piece of the student's work. They **never state the corrected term, the corrected line or the final answer**; the engine checks each one before returning it.
- Each text is at most two short sentences.
- **Maths marking.** `hint_marked` and `diagnosis.explanation_marked` are the same texts as `hint` and `explanation`, with every piece of maths wrapped in single backticks. The content between backticks is student notation (the input conventions above), so it can be typeset with `latex_preview`; if that returns `ok: false`, show it as code. `hint` and `explanation` are the marked text with the backticks removed, so a consumer that ignores the new fields keeps working. `diagnosis.label` never contains maths.
- Hints for `incomplete` and `unparseable` results are unchanged, and there `hint_marked` equals `hint` (both may contain backticks).
- When `diagnosis.confidence` is below 0.6 (and for `unknown`), `label` is "This line does not follow" and no text names a cause. `type` is still the engine's best guess, so do not turn it into a sentence of your own. The same happens for `dropped_term` when both lines have the same kinds of part.
- The engine never throws to the caller: internal failures become `final_status: "unparseable"` with a friendly `detail`.

### Error taxonomy (`diagnosis.type`)

| type | label | typical example |
| --- | --- | --- |
| `sign_error` | A plus or minus flipped | `-(x-3)` → `-x-3` |
| `arithmetic_slip` | A number went wrong | `2·7 = 12` |
| `distribution_error` | Bracket only partly multiplied | `3(x+2)` → `3x+2` |
| `exponent_rule_error` | Powers joined the wrong way | `x^2·x^3` → `x^6` |
| `fraction_error` | A fraction step went wrong | `1/a + 1/b` → `2/(a+b)` |
| `dropped_term` | Something went missing | a term disappears |
| `power_rule_error` | Derivative of a power | `d/dx x^3` → `3x^3` or `x^2` |
| `missing_chain_rule` | The inside was forgotten | `d/dx sin(3x)` → `cos(3x)` |
| `product_rule_error` | Derivative of a multiplication | `(fg)'` → `f'g'` |
| `quotient_rule_error` | Derivative of a fraction | wrong order or sign in the numerator |
| `trig_derivative_error` | Derivative of a trig function | `d/dx cos x` → `sin x` |
| `exp_log_error` | Derivative of e or ln | `d/dx ln(x)` → `1`, `d/dx e^(2x)` → `e^(2x)` |
| `integration_error` | Going back from a derivative | `∫x^2` → `x^3` |
| `invalid_equation_step` | The two sides lost balance | operation applied to one side only |
| `lost_solution` | An answer went missing | dividing both sides by `x` |
| `extraneous_solution` | An answer that does not work | squaring both sides, not checking |
| `unknown` | This line does not follow | none of the above matched |

`probe` compares line `index` with the line above it for the "find it first" step. It returns
`{"ok": false}` when there is nothing safe to show, otherwise `{"ok": true, "kind": "same" | "differ",
"above_index": int | null, "type": ...}` with `type` one of `solutions` (no numbers), `root` (`x` satisfies this
line but not the one above, and never solves the problem), `value` or `slope` (`x`, `above`, `line`). The leak
rules per problem type are in `probe.py`. It does not change any verdict.

`value_table` returns `{"ok": true, "xs": [...], "problem": [...], "lines": [[...]], "same": [...], "links": [...], "gaps": [...]}` (`links`: is line i equivalent to line i+1; `gaps`: a line's distance from the problem when it is the same for every x, else null) for
simplify, expand and factor problems (every line must equal the expression) and `{"ok": false}` otherwise or
when the expression is constant. An x is listed only if every line is defined there and matches the problem
exactly when it is equivalent to it.

Engine timing: ≤ 1.5 s per check in Pyodide for bank problems. Prefer fast
numeric equivalence (random sample points, several trials, domain-safe) and
use symbolic simplification only to confirm; never call unbounded `simplify`
on large expressions.

## Web worker bridge

The worker loads Pyodide from the jsDelivr CDN (pin an exact version whose
bundled SymPy works with the engine), loads the `sympy` package, writes every
file listed in `/engine/manifest.json` into the Pyodide FS under
`/home/pyodide/line_three_engine/`, imports `line_three_engine.api`, and answers
messages `{id, fn: "check" | "preview" | "spoiler" | "info", payload}` with
`{id, ok, result | error}`. `web/scripts/sync-engine.mjs` copies engine files
and data into `web/public/` and writes the manifest; `npm run dev` and
`npm run build` run it first.

## Progress log

Append one line per milestone: `echo "OK: <agent>: <milestone>" >> .swarm/progress.log`
(or `FAIL: ...`). Keep milestone names short.
