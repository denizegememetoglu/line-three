# Line Three

Type your maths working line by line. Line Three finds the first line that breaks, says what probably happened and asks a question that points at it, without showing the answer.

![The opening puzzle after line 3 is found](docs/assets/screenshot.png)

**Try it:** https://denizegememetoglu.github.io/line-three/

**Demo video (1:31):** https://youtu.be/GndSmuywjlU

The first screen is a puzzle: four lines, a right answer, and one line that is wrong. Pick it, then slide `x` along the bottom.

## The problem

A wrong final answer does not show which step failed. Some good tools already check work line by line, and solvers and chatbots can hand over the whole solution. Line Three is built around one habit: look for the break in your own work first, then get it confirmed.

When a line is wrong, you are asked to pick it before it is revealed (you can skip this, or turn it off in Settings). The part that decides which line is wrong is not a language model. It is SymPy, so the same input gives the same verdict every time.

## How it works

You pick a problem (or type your own) and write your solution one step per line. Line Three checks each line against the one before it with a computer algebra system. The first line that is not equivalent to its predecessor changes colour and slips sideways. For expressions, each line is coloured by its value at the chosen `x`, so lines that agree share a colour and a wrong line stands out. Matching at one `x` is only the picture; the verdict comes from the algebra check. The engine then looks at how the two lines differ and names the most likely mistake from a fixed list, then offers up to three hints that get more specific but never contain the corrected line or the final answer.

![Architecture](docs/assets/architecture.svg)

- The engine is plain Python with SymPy (`engine/line_three_engine`). It runs in the browser through Pyodide, inside a Web Worker so the page stays responsive.
- Equivalence checks use random sample points first and symbolic confirmation second, so a check stays inside the time budget (target 1.5 s per check on bank problems).
- Every hint, and every optional LLM reply, goes through a spoiler guard that rejects text stating the final answer, including LaTeX, Unicode, Markdown and rearranged forms (red-team numbers below). Hints are also written so they never print the corrected line.
- The optional AI layer ("Talk it through" and "Scan handwritten work") uses your own API key. The LLM never decides whether a line is right. It only talks, and the guard checks what it says.

## What it catches

| Area | Mistakes named |
| --- | --- |
| Algebra | sign slip, arithmetic slip, distribution error, exponent rule error, fraction error, dropped term |
| Derivatives | power rule slip, missing chain rule, product rule error, quotient rule error, trig derivative slip, exp/log rule slip |
| Integrals | antiderivative error |
| Equations | unbalanced step, lost solution (dividing by x), extra solution (squaring without checking) |
| Anything else | "something changed", with the first changed line still marked |

The full list of 17 types is in [docs/CONTRACT.md](docs/CONTRACT.md).

## Evaluation

I did not want to claim it works from a handful of demos, so there are three test sets and a red-team of the spoiler guard. Everything is reproducible from `eval/`.

| Set | Attempts | What it is |
| --- | --- | --- |
| Synthetic | 654 (564 wrong, 49 correct, 41 unfinished) | one known mistake of each type injected into the 49 verified reference solutions in `data/problems.json` |
| Hand-written | 273 (168 wrong, 78 correct, 27 unfinished) | attempts in the notation students actually type (`6xcos(3x^2)`, `sinx`, `y' = ...`); used while improving the engine |
| Held-out | 379 (199 wrong, 123 correct, 57 unfinished) | written by a separate AI agent that could not see the engine code, 228 attempts on 56 problems the engine never saw; labels verified with SymPy; first run as a smoke test during engine work, so not perfectly sealed |

| Metric | Synthetic | Hand-written | Held-out |
| --- | --- | --- | --- |
| First wrong line found | 100% | 100% | 100% |
| Mistake type named correctly | 92.6% | 79.2% | 70.4% (82.9% counting labelled alternatives) |
| False alarms on correct solutions | 0 of 49 | 0 of 78 | 0 of 123 |
| Unfinished work recognised | 100% | 96.3% | 96.5% |
| Hints that state the answer | 0 of 1,733 | 0 of 530 | 0 of 508 |
| Check time, median / p95 (native CPython) | 51 / 107 ms | 41 / 90 ms | 34 / 100 ms |

In the browser (Pyodide) a check takes a median of 95 ms of engine time (90th percentile 146 ms, 69 checks on a 2019 laptop, Core i5-8265U), and the result is on screen a median of 0.24 s after the click. The puzzles need no engine, so they are ready as soon as the page is. The engine itself (Python and SymPy) downloads in the background on the first visit; you can type while it loads.

Baselines: a checker that only looks at the final answer finds the first wrong line in 80.0% of synthetic and 76.8% of hand-written wrong attempts (only when the mistake is on the last line) and cannot name a mistake; always guessing the most common mistake type scores 14.4% and 23.2%.

Why localization is 100%: every line is checked for equivalence with the line before it by a computer algebra system, so finding the first line that does not follow is close to exact by construction. The hard parts are naming the mistake, where the held-out set shows real room to improve, and never raising a false alarm on correct work.

Spoiler guard (`eval/guard`): of 498 template replies that state the answer in 11 formats (plain text, three LaTeX delimiters, Unicode, Markdown, rearranged and prefixed forms), the first version of the guard blocked 324; it now blocks all 498. A separate model that never saw the guard code wrote two blind sets of 98 leaky and 98 safe replies. On the second set the guard blocked 92 leaks on the first run, with 1 false block; after fixing the gaps it exposed, 96 of 98 with none. Details in [eval/guard/README.md](eval/guard/README.md).

Charts: [eval/results/localization.png](eval/results/localization.png), [eval/results/per_type.png](eval/results/per_type.png), [eval/results/confusion.png](eval/results/confusion.png), [eval/guard/results/guard.png](eval/guard/results/guard.png). Full reports: `eval/results/report.md`, `eval/heldout/results/report.md`, `eval/guard/results/report.md`.

Limits: all three sets were written with AI help to imitate student work rather than collected from students, and a mistake label is a judgement about what the student probably did. The sets show what the engine recognises, not whether students learn more. No classroom study has been run yet; a small pilot is the next step.

Reproduce:

```bash
eval/.venv/bin/python eval/run_eval.py            # synthetic + hand-written -> eval/results/
eval/.venv/bin/python eval/heldout/run_heldout.py # held-out -> eval/heldout/results/
eval/.venv/bin/python eval/guard/run_guard.py     # spoiler guard red-team -> eval/guard/results/
```

## Privacy

The core needs no account, no API key and no network after the page and Pyodide have loaded. Your work is checked in the tab and is not sent anywhere. If you turn on the optional AI layer, your key stays in your browser and the text you send goes to the provider you chose, and only then.

## Accessibility

Colour is never the only signal: a wrong line also moves, its sign becomes ≠ and the headline names it. Everything works from the keyboard, reduced motion is respected and the layout is checked at phone width. Automated axe-core checks (Playwright) report zero violations on the main screens. I have not had a formal accessibility audit.

## Run it locally

Engine tests (Python 3.11+):

```bash
cd engine
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
```

Web app (Node 20+):

```bash
cd web && npm i && npm run dev
```

Evaluation (from the repository root):

```bash
python -m venv eval/.venv && eval/.venv/bin/pip install -r eval/requirements.txt
eval/.venv/bin/python eval/run_eval.py
```

The web build copies the engine and data files into `web/public/` first, so there is a single source for the Python code.

## Project structure

```
engine/line_three_engine/  parser, step checker, diagnosis, hints, spoiler guard (Python + SymPy)
engine/tests/              pytest suite
data/                      problem bank and curated wrong solutions
web/                       Vite + React + TypeScript app, Pyodide worker, optional LLM layer
eval/                      seeded-error benchmark and results
docs/                      engine and web notes, JSON contract
```

## Limitations

- It checks equivalence of lines, not whether a line is a sensible move. A correct but pointless step passes.
- The problem bank covers algebra, equations, derivatives and integrals at first-year level. Custom problems work for the same families, but a step outside what the parser understands is reported as unreadable.
- Diagnosis is a ranked guess from a fixed list. When nothing matches it says "something changed" rather than inventing a reason.
- Free-form word problems and proofs are out of scope.
- Handwriting transcription depends on the LLM you connect and can misread symbols. You can edit the transcribed lines before checking.
- Pyodide needs a modern browser and a one-time download of a few tens of MB.

## AI disclosure

I built Line Three with the help of AI coding agents (Claude Code). The math checking is deterministic SymPy, not a language model. The optional LLM layer only handles conversational hints and photo transcription, and every reply passes through the SymPy spoiler guard.

Author: Deniz Ege Memetoğlu, master's student at Izmir Institute of Technology (IYTE), Turkey. Solo entry.

## License

MIT, see [LICENSE](LICENSE).
