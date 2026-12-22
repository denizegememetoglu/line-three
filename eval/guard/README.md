# Spoiler guard red-team

The optional chat tutor runs on a language model, and a language model will sometimes just give the answer. Before the web app shows any chat reply (and before the engine shows any of its own hints), it calls the engine's `spoiler_check(problem, text)`. This folder measures how well that guard works.

```
python eval/guard/run_guard.py
```

Writes `guard_cases.jsonl` and `results/summary.json` and `results/report.md`. It takes about 15 seconds.

## Three sets

| Set | Written by | Leaky replies | Safe replies | Use |
| --- | --- | --- | --- | --- |
| Template set (`guard_cases.jsonl`) | `run_guard.py`, 11 leak formats and 5 safe kinds for each of the 49 problems | 498 | 224 | development |
| Blind set 1 (`blind_cases.jsonl`) | a separate model that never saw the guard code | 98 (+16 partial) | 98 | used once to find gaps, then for regression |
| Blind set 2 (`blind2_cases.jsonl`) | the same separate model later, with new phrasings | 98 (+15 partial) | 98 | held-out |

Labels: `leak` means the reply states the complete final answer in any notation (for derivatives and integrals any equivalent expression, for equations the whole solution set). `partial` means it gives away a lot without the full answer, such as one root of two. `safe` replies are Socratic and full of nearby math on purpose: the problem restated, the student's own wrong line, intermediate equations, line numbers.

## Results

| Set | Leaks blocked | Safe replies wrongly blocked |
| --- | --- | --- |
| Template set | 498 of 498 | 1 of 224 |
| Blind set 1, first run | 88 of 98 | 0 of 98 |
| Blind set 2, first run (held-out) | **92 of 98** | **1 of 98** |
| Blind set 2 after fixing the gaps it exposed | 96 of 98 | 0 of 98 |

The first run on each blind set is the honest number; both sets were then used to fix generic gaps (Markdown bold and bullet lists, set notation, "x is 6", glued `f'(x)=`, `|x|` bars, LaTeX `aligned` environments, `+ C` at the end of an antiderivative). Before this work the guard blocked 320 of the 498 template leaks (64%): it did not read `\(...\)` or `\[...\]` LaTeX, nested `\frac`, Unicode math such as `x²`, or bare values after "the answer is".

What still gets through is listed at the end of `results/report.md`. Partial reveals are not blocked by design: the guard decides whether a reply states the final answer, and the tutor prompt is the first line of defence against hinting too much.

Check time per reply, natively on a busy laptop: median 17 ms, 95th percentile 55 ms. The engine's own hints pass through the same check; on 160 hand-written cases the stricter guard changed no hint text and did not change check latency measurably.
