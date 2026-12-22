# Line Three evaluation

Measures how well the engine (`engine/line_three_engine`) finds the first wrong line of a worked solution, names the
mistake, stays quiet on correct work, and avoids leaking answers in hints. Two case sets are reported separately.

## What is measured

| Metric | Definition |
|---|---|
| Detection | error cases the engine marks `incorrect` |
| Localization | `first_error_index` equals the seeded/labelled index |
| Diagnosis | `diagnosis.type` equals the label (also given correct localization; per-type precision, recall, F1; confusion matrix) |
| False alarms | correct solutions not marked `correct` |
| Incomplete detection | valid-but-unfinished solutions marked `incomplete` |
| Spoiler rate | hints (levels 1 to 3 on error cases) flagged by `api.spoiler_check`; must be 0 |
| Unparseable / exceptions | cases with an unreadable line / engine failures (counted, never crash the run) |
| Latency | wall time of one `check_solution` call, p50, p95, max (native CPython) |

Baselines: (1) final-answer-only checker (correct iff the last line is right; it can only point at the last line);
(2) no diagnosis (same localization, type `unknown`, plus a majority-type guess as chance level).

## Case sets

- **Synthetic** (`cases.jsonl`, 654 cases, seed 20261212): `generate.py` takes every reference solution in
  `data/problems.json`, and for every applicable mutation operator mutates line k (every k where it applies).
  Operators: sign flip, drop a term, arithmetic slip, distribute to the first term only, exponent-rule misuse,
  fraction error, power-rule slip, missing chain factor, product rule as f'g', quotient numerator swap, trig sign slip,
  exp/log slip, antiderivative slip, one-sided equation operation, divide by x (lost solution), keep an extraneous root.
  Each wrong line is verified with SymPy to differ from the reference line. The solution is then either truncated at the
  mistake or continued with one line that follows correctly from the wrong line (chosen by the seeded RNG; both styles are
  used for rare types). Unmutated reference solutions are `correct` cases; prefixes that are valid but unfinished
  (unevaluated `d/dx`, not expanded or factored, variable not isolated) are `incomplete` cases. At most 80 error cases per type,
  drawn round-robin across problems.
- **Hand-written** (`real_cases.jsonl`, built by `build_real_cases.py` when present): realistic student attempts written
  by hand in varied notation, labels verified with SymPy independently of the engine.

## Reproduce

```bash
uv venv eval/.venv --python 3.12 && uv pip install -p eval/.venv/bin/python sympy==1.14.0 matplotlib pytest
eval/.venv/bin/python eval/validate_bank.py        # bank check (also checks the engine marks references correct)
eval/.venv/bin/python eval/build_demos.py          # validates and writes data/demo_cases.json
eval/.venv/bin/python eval/run_eval.py             # everything: cases if missing, run, report, charts (2 workers)
eval/.venv/bin/python eval/run_eval.py --quick     # 100 synthetic cases plus the hand-written set
eval/.venv/bin/python eval/run_eval.py --regen     # regenerate cases.jsonl first
```

Outputs in `eval/results/`: `summary.json`, `report.md`, `predictions.jsonl`, `localization.png`, `per_type.png`,
`latency.png`, `confusion.png`.

## Threats to validity

- Synthetic errors are clean single-site slips, not real student behaviour; the hand-written set exists to check this.
- The same author wrote the bank, the mutations, the hand-written cases and the engine; blind spots can be shared.
  There is no independent annotator.
- Labels can be contestable: the same wrong line can come from different slips (see the per-operator table in the report).
- Some types rest on few distinct problems (`lost_solution`, `extraneous_solution`).
- Exactly one mistake per solution, earlier lines always correct; multi-mistake work is not covered.
- Latency is native CPython on one laptop, not Pyodide in a browser.
- The spoiler rate uses the engine's own `spoiler_check`.
- Radical equations: the reference for `eq-radical-01` ends with `x = 2` after the factored line (the check step is implicit),
  and the extraneous case is the last line `x = 2 or x = -1`. This convention must be supported by the engine.
