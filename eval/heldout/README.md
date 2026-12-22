# Held-out test set

Purpose: an honest final score for Line Three. Two earlier test sets were used to improve the engine, so their numbers are optimistic. This set was written independently and is meant to be run once at the end.

## Independence rules followed
- Author read only `docs/CONTRACT.md`, `data/problems.json`, the docstring of `engine/line_three_engine/parse.py` and the notation section of `docs/ENGINE.md`.
- Did not read other engine source, engine tests, `eval/cases.jsonl`, `eval/real_cases*`, `REAL_CASES_FINDINGS.md` or `eval/results/*`.
- Engine behaviour was never consulted when writing or labelling. Only `parse_math` is imported (for text to SymPy). The single smoke run after the set was frozen changed nothing in the set.
- Files only under `eval/heldout/`.

## Composition (379 attempts)
- Source: 151 on bank problems (40%), 228 on new problems written inline in the CONTRACT schema (60%).
- Status: 123 correct (32%), 199 incorrect (52%), 57 incomplete (15%).
- Types: derivative 102, solve 93, integral 51, simplify 47, factor 45, expand 41.
- Wrong attempts carry the first wrong line index, a taxonomy type, and optional `alt_types` where a student mistake is honestly ambiguous. Exact accuracy uses `error_type` only; the "+alt" figure also accepts `alt_types`.
- Notation varies: spaces or none, `*`, `·`, implicit products, `^` and `²`/`³`, `sqrt`/`√`, `e^(2x)`, `ln x`, `|x|`, `sec^2(x)`, `f'(x) =`, `y' =`, `x = ±3`, `+-`, `x = 2 or x = -3`, `x = 0, x = 5`, `+ C` and `+ c`, and one integral without `+ C`.
- Fields per case in `heldout_cases.jsonl`: `id`, `source`, `problem_type`, `problem_id` (bank) or `problem` (inline), `steps`, `expected_status` (`correct|incorrect|incomplete`), `first_wrong_index` (0-based into `steps`), `error_type`, `alt_types`, optional `parser_note`.

## How labels were verified
`verify_heldout.py` (writes `verification.json`) re-checks everything with SymPy, written separately from the engine:
- Equivalence: derivative lines against `diff(expr)` after `doit()`, integral lines by differentiating (with `C` dropped, real `x`), simplify/expand/factor lines against the problem expression, solve lines by `solveset` over the reals. Equation lines that only gain roots (squaring) count as valid, root lists must match exactly.
- Finished form: derivative has no `d/dx`; expand has no unexpanded products and like terms combined; factor has irreducible bases and no content inside brackets; simplify is no more complex than the reference answer; solve is a root list with no unsimplified radicals or fractions.
- Correct: every line equivalent and last line finished. Incorrect: lines before the label equivalent, the labelled line not. Incomplete: all equivalent, last line unfinished.
- Every new problem's `reference_steps` pass the same check as correct.
- Mutation sanity check: flipping each label (status or index) makes the verifier fail for all 379 cases.
- Result: 435 checks (379 attempts and 56 new-problem reference solutions), 0 failures. `parser_note`: lowercase `+ c` is rejected by `parse_math` (the engine integral layer reads it), so the verifier maps it to `C`.
- The taxonomy type itself is a human judgement about what the student likely did; SymPy cannot verify it. That is why `alt_types` exists.

## How to run
```
cd line-three
nice -n 10 eval/.venv/bin/python eval/heldout/build_heldout.py     # regenerate heldout_cases.jsonl (optional)
nice -n 10 eval/.venv/bin/python eval/heldout/verify_heldout.py    # re-verify labels (optional)
nice -n 10 eval/.venv/bin/python eval/heldout/run_heldout.py       # run engine, writes results/
```
Outputs: `results/summary.json`, `results/report.md`, `results/cases.jsonl`. At most 2 worker processes. Each case runs `check_solution` at hint level 1 (latency, metrics) and level 3 (extra spoiler check).

## Threats to validity
- One author and one writing style; real students make messier input than hand-written attempts.
- Taxonomy labels are subjective for ambiguous slips (for example a wrong factor pair is `arithmetic_slip` or `unknown`); `alt_types` softens but does not remove this.
- "Finished" is decided by my own rules, which may differ from the engine's by taste (simplify especially).
- Small cells: per type and per source splits have few wrong cases, so percentages carry wide error bars.
- New problems are of bank-like difficulty and use the same six types; harder or more exotic problems are not covered.
- The set is no longer blind once its results are used to tune the engine. The numbers in `results/` from the pipeline smoke test were produced before any engine change; the lead reruns after final changes.
