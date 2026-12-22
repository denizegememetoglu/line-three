# Held-out evaluation report

Engine: `line-three-engine` version `1.1.0`, sympy `1.14.0`. Cases: 379 (151 on bank problems, 228 on new problems). Wall time 14.5 s with 2 workers.

Definitions: detection = wrong attempt gets final_status `incorrect`; locate = detected and first_error_index equals the label; diagnosis exact / +alt are over all wrong attempts (a miss anywhere before counts as a miss); false alarm = correct attempt not reported `correct`; incomplete = incomplete attempt reported `incomplete`; spoiler = `api.spoiler_check` flags a returned hint (level 1 and level 3 hints).

### Overall and bank vs new

| group | n | detect% | locate% | diag exact% | diag +alt% | false alarm% | incomplete% | unparse | spoiler L1% | spoiler L3% | p50 ms | p95 ms | max ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 379 | 100.0 | 100.0 | 70.4 | 82.9 | 0.0 | 96.5 | 0 | 0.0 | 0.0 | 34.3 | 99.9 | 160.7 |
| bank | 151 | 100.0 | 100.0 | 69.8 | 84.9 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 33.5 | 103.3 | 160.7 |
| new | 228 | 100.0 | 100.0 | 70.8 | 81.4 | 0.0 | 95.2 | 0 | 0.0 | 0.0 | 36.4 | 98.7 | 140.3 |

### By problem type

| group | n | detect% | locate% | diag exact% | diag +alt% | false alarm% | incomplete% | unparse | spoiler L1% | spoiler L3% | p50 ms | p95 ms | max ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| simplify | 47 | 100.0 | 100.0 | 66.7 | 70.8 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 34.9 | 113.1 | 157.3 |
| expand | 41 | 100.0 | 100.0 | 57.1 | 76.2 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 25.4 | 65.1 | 69.0 |
| factor | 45 | 100.0 | 100.0 | 68.4 | 89.5 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 18.2 | 99.6 | 140.3 |
| solve | 93 | 100.0 | 100.0 | 84.4 | 91.1 | 0.0 | 88.9 | 0 | 0.0 | 0.0 | 32.2 | 85.5 | 99.9 |
| derivative | 102 | 100.0 | 100.0 | 75.0 | 86.7 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 41.8 | 98.7 | 129.1 |
| integral | 51 | 100.0 | 100.0 | 53.3 | 73.3 | 0.0 | None | 0 | 0.0 | 0.0 | 53.7 | 119.8 | 160.7 |

### By source and type

| group | n | detect% | locate% | diag exact% | diag +alt% | false alarm% | incomplete% | unparse | spoiler L1% | spoiler L3% | p50 ms | p95 ms | max ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bank/simplify | 19 | 100.0 | 100.0 | 72.7 | 72.7 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 35.7 | 157.3 | 157.3 |
| bank/expand | 16 | 100.0 | 100.0 | 44.4 | 66.7 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 32.8 | 59.2 | 59.2 |
| bank/factor | 17 | 100.0 | 100.0 | 57.1 | 85.7 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 14.5 | 66.7 | 66.7 |
| bank/solve | 37 | 100.0 | 100.0 | 84.2 | 94.7 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 27.2 | 72.1 | 76.5 |
| bank/derivative | 42 | 100.0 | 100.0 | 75.0 | 92.9 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 41.8 | 97.6 | 113.3 |
| bank/integral | 20 | 100.0 | 100.0 | 58.3 | 75.0 | 0.0 | None | 0 | 0.0 | 0.0 | 66.4 | 160.7 | 160.7 |
| new/simplify | 28 | 100.0 | 100.0 | 61.5 | 69.2 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 34.9 | 90.5 | 113.1 |
| new/expand | 25 | 100.0 | 100.0 | 66.7 | 83.3 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 13.0 | 65.8 | 69.0 |
| new/factor | 28 | 100.0 | 100.0 | 75.0 | 91.7 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 27.1 | 104.0 | 140.3 |
| new/solve | 56 | 100.0 | 100.0 | 84.6 | 88.5 | 0.0 | 83.3 | 0 | 0.0 | 0.0 | 40.5 | 90.1 | 99.9 |
| new/derivative | 60 | 100.0 | 100.0 | 75.0 | 81.2 | 0.0 | 100.0 | 0 | 0.0 | 0.0 | 41.8 | 112.4 | 129.1 |
| new/integral | 31 | 100.0 | 100.0 | 50.0 | 72.2 | 0.0 | None | 0 | 0.0 | 0.0 | 49.9 | 111.4 | 112.7 |

Conditional rates (overall): locate given detected 100.0%, diagnosis exact given localized 70.4%, with alt 82.9%. Engine exceptions: 0.

Per-case results are in `cases.jsonl` (same directory).
