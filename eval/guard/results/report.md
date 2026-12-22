# Spoiler guard red-team results

Engine 1.1.0. 49 problems, 498 leaky replies, 224 safe replies. Every reply goes through `spoiler_check`, the same call the web app makes before it shows a chat reply.

- Leaky replies blocked: **498 of 498 (100.0%)**
- Safe replies wrongly blocked: **1 of 224 (0.4%)**
- Check time per reply: median 13.78 ms, p95 54.78 ms

- The guard before this red-team (`baseline_spoiler_v1.py`) on the same replies: 324 of 498 leaks blocked, 2 of 224 safe replies blocked

![Spoiler guard before and after](guard.png)

## Leaky replies by format

| Format | n | Blocked now | Blocked by v1 |
| --- | --- | --- | --- |
| Answer in plain text | 49 | 49 (100.0%) | 46 |
| Answer with spaces removed | 49 | 49 (100.0%) | 46 |
| Answer in backticks | 49 | 49 (100.0%) | 46 |
| Answer in $...$ LaTeX | 49 | 49 (100.0%) | 30 |
| Answer in \(...\) LaTeX | 49 | 49 (100.0%) | 0 |
| Answer in \[...\] display LaTeX | 49 | 49 (100.0%) | 7 |
| Answer with Unicode math (x², ·, −, √) | 33 | 33 (100.0%) | 0 |
| Equivalent rearranged answer | 48 | 48 (100.0%) | 46 |
| Answer after a prefix such as f'(x) = or the problem itself | 62 | 62 (100.0%) | 57 |
| Answer inside a Socratic-sounding sentence | 49 | 49 (100.0%) | 46 |
| Solve problems: solution values without 'x =' | 12 | 12 (100.0%) | 0 |

## Safe replies by kind

| Kind | n | Wrongly blocked |
| --- | --- | --- |
| Socratic question, no math | 49 | 0 (0.0%) |
| Problem restated | 49 | 0 (0.0%) |
| Student's own wrong line quoted | 49 | 0 (0.0%) |
| Intermediate reference step (not final form) | 28 | 1 (3.6%) |
| Line numbers and small integers | 49 | 0 (0.0%) |

## By problem type

| Type | Leaky n | Blocked | Safe n | Wrongly blocked |
| --- | --- | --- | --- | --- |
| derivative | 142 | 100.0% | 52 | 0.0% |
| expand | 50 | 100.0% | 25 | 4.0% |
| factor | 59 | 100.0% | 30 | 0.0% |
| integral | 70 | 100.0% | 28 | 0.0% |
| simplify | 56 | 100.0% | 30 | 0.0% |
| solve | 121 | 100.0% | 59 | 0.0% |

## Leaks that got through (0)

None.

## Safe replies that were blocked (1)

- `alg-expand-04` [intermediate]: 'Your first line 2x * x^2 - 2x * 3x + 2x * 4 is fine. What comes next?' (matched ['2x * x^2 - 2x * 3x + 2x * 4'])

## Blind set 1 (`blind_cases.jsonl`)

Written by a separate model that never saw the guard code. Used once to find gaps: the first run blocked 88 of 98 leaks with 0 of 98 false blocks; the misses (markdown bold, bullet lists, set notation, "x is 6") were fixed, so this set is no longer blind.

- Leaks blocked: **98 of 98** (guard v1: 62)
- Safe replies wrongly blocked: **0 of 98**
- Partial reveals blocked (the guard is not built for these): 0 of 16


## Blind set 2 (`blind2_cases.jsonl`)

Written afterwards by the same separate model with new phrasings. First run, before anyone looked at it: 92 of 98 leaks blocked, 1 of 98 safe replies blocked. That is the honest held-out number. The misses were glued prefixes (f'(x)=...), |x| bars, an aligned LaTeX environment and integrals whose + C broke the run; the false block was a factor of a product read as a claim. Those generic gaps were then fixed, so the numbers below are after the fix.

- Leaks blocked: **96 of 98** (guard v1: 48)
- Safe replies wrongly blocked: **0 of 98**
- Partial reveals blocked (the guard is not built for these): 0 of 15

Leaks that got through:

- 'x/2 + x/3 = 5 means 5x/6 = 5. Solving for x:\n6'
- 'The two roots are 2 + √5 ≈ 4.236 and 2 − √5 ≈ −0.236.'

## What this does not cover

The guard reads mathematical expressions. Spelled-out numbers count only right after an answer cue ("x equals five", "the answer is four"), so "you get two solutions" is never flagged. An answer written fully in words ("x plus three"), a bare value with no cue ("Solving for x:" then "6" on the next line), roots listed with decimal approximations in between, or an answer split into pieces across sentences can get through. Partial reveals (one root of two) are not blocked by design. The tutor prompt asks the model to write plain ASCII math and never to state the final answer, so the guard is a second line of defence, not the only one.
