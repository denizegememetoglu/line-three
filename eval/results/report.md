# Line Three benchmark report

Engine version `1.1.0` (SymPy 1.14.0); seed 20261212.

Two case sets are reported separately: **synthetic** (seeded by mutation operators, large, labels by construction) and **hand-written** (realistic student attempts written by hand, smaller, labels verified with SymPy). Headline claims should lean on the hand-written set for realism and on the synthetic set for breadth.

## Synthetic seeded-error benchmark

654 cases: 564 error, 49 correct, 41 incomplete.

| Metric | Line Three | Final-answer-only baseline |
|---|---|---|
| Wrong solutions detected | 100.0% | 100.0% |
| First wrong line located exactly | 100.0% | 80.0% |
| Mistake type named correctly | 92.6% | 0% (cannot diagnose) |
| Type correct given the line was found | 92.6% | n/a |
| Line and type both correct | 92.6% | 0% |
| False alarms on correct solutions | 0.0% | 0.0% |
| Unfinished answers recognised as incomplete | 100.0% | 0.0% |
| Hints that leak the answer (spoiler rate) | 0.00% (0 of 1733 hints) | n/a |
| Cases with a line the parser could not read | 0 | n/a |
| Engine exceptions | 0 | n/a |

### What diagnosis adds

With diagnosis switched off Line Three keeps the same localization (100.0%) but every case would read `unknown` (0% type accuracy). Always guessing the most frequent type (`invalid_equation_step`) scores 14.4%, the chance-level reference for the diagnosis row. The final-answer-only baseline cannot localize: it points at the last line, which is right only when the mistake is on the last line (100.0% of truncated cases, 0.0% of cases where the student kept going from the wrong line).

### Breakdowns (error cases)

**By topic**

| Group | n | Localization | Diagnosis |
|---|---|---|---|
| algebra | 159 | 100.0% | 84.9% |
| derivatives | 143 | 100.0% | 95.1% |
| equations | 183 | 100.0% | 96.2% |
| integrals | 79 | 100.0% | 94.9% |

**By solution style**

| Group | n | Localization | Diagnosis |
|---|---|---|---|
| continued | 113 | 100.0% | 93.8% |
| truncated | 451 | 100.0% | 92.2% |

**By position of the mistake**

| Group | n | Localization | Diagnosis |
|---|---|---|---|
| first line | 269 | 100.0% | 90.7% |
| later line | 295 | 100.0% | 94.2% |

### Per-type precision and recall

| Type | Support | Predicted | Precision | Recall | F1 |
|---|---|---|---|---|---|
| sign_error | 80 | 80 | 93.8% | 93.8% | 93.8 |
| arithmetic_slip | 80 | 83 | 88.0% | 91.2% | 89.6 |
| distribution_error | 27 | 27 | 96.3% | 96.3% | 96.3 |
| exponent_rule_error | 7 | 6 | 100.0% | 85.7% | 92.3 |
| fraction_error | 13 | 7 | 100.0% | 53.8% | 70.0 |
| dropped_term | 80 | 75 | 85.3% | 80.0% | 82.6 |
| power_rule_error | 42 | 41 | 100.0% | 97.6% | 98.8 |
| missing_chain_rule | 11 | 11 | 100.0% | 100.0% | 100.0 |
| product_rule_error | 15 | 20 | 75.0% | 100.0% | 85.7 |
| quotient_rule_error | 21 | 21 | 100.0% | 100.0% | 100.0 |
| trig_derivative_error | 18 | 18 | 100.0% | 100.0% | 100.0 |
| exp_log_error | 16 | 15 | 100.0% | 93.8% | 96.8 |
| integration_error | 61 | 59 | 100.0% | 96.7% | 98.3 |
| invalid_equation_step | 81 | 79 | 100.0% | 97.5% | 98.8 |
| lost_solution | 11 | 11 | 100.0% | 100.0% | 100.0 |
| extraneous_solution | 1 | 1 | 100.0% | 100.0% | 100.0 |

Precision counts predictions of a type over all error cases of this set; n/a means the type was never predicted or has no support.

### Diagnosis by mutation operator

| Operator | Label | n | Type correct |
|---|---|---|---|
| add_tops_and_bottoms | fraction_error | 9 | 77.8% |
| arithmetic_slip | arithmetic_slip | 80 | 91.2% |
| binomial_square_split | exponent_rule_error | 1 | 0.0% |
| derivative_exp_log | exp_log_error | 16 | 93.8% |
| derivative_missing_chain_rule | missing_chain_rule | 11 | 100.0% |
| derivative_power_rule | power_rule_error | 42 | 97.6% |
| derivative_product_rule | product_rule_error | 15 | 100.0% |
| derivative_quotient_rule | quotient_rule_error | 21 | 100.0% |
| derivative_trig_derivative | trig_derivative_error | 18 | 100.0% |
| distribute_first_only | distribution_error | 21 | 95.2% |
| divide_by_x | lost_solution | 11 | 100.0% |
| divide_first_term_only | fraction_error | 4 | 0.0% |
| divide_one_side | invalid_equation_step | 6 | 100.0% |
| drop_term | dropped_term | 80 | 80.0% |
| exponent_rule | exponent_rule_error | 6 | 100.0% |
| foil_skip_cross | distribution_error | 6 | 100.0% |
| integrate_differentiated | integration_error | 12 | 83.3% |
| integrate_divide_old_exponent | integration_error | 6 | 100.0% |
| integrate_forgot_divide | integration_error | 10 | 100.0% |
| integrate_ln_wrong | integration_error | 2 | 100.0% |
| integrate_scale_slip | integration_error | 25 | 100.0% |
| integrate_trig_sign | integration_error | 3 | 100.0% |
| integrate_trig_swap | integration_error | 3 | 100.0% |
| keep_extraneous_root | extraneous_solution | 1 | 100.0% |
| move_term_keep_sign | sign_error | 11 | 90.9% |
| multiply_one_side | invalid_equation_step | 8 | 100.0% |
| remove_term_one_side | invalid_equation_step | 67 | 97.0% |
| sign_flip | sign_error | 69 | 94.2% |

### Confusion matrix (rows: true type, columns: predicted)

| true \ predicted | sign_error | arithmetic_slip | distribution_error | exponent_rule_error | fraction_error | dropped_term | power_rule_error | missing_chain_rule | product_rule_error | quotient_rule_error | trig_derivative_error | exp_log_error | integration_error | invalid_equation_step | lost_solution | extraneous_solution | unknown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sign_error | 75 | 5 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| arithmetic_slip |  | 73 |  |  |  | 7 |  |  |  |  |  |  |  |  |  |  |  |
| distribution_error | 1 |  | 26 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| exponent_rule_error |  |  | 1 | 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| fraction_error |  | 2 |  |  | 7 |  |  |  |  |  |  |  |  |  |  |  | 4 |
| dropped_term | 2 | 3 |  |  |  | 64 |  |  | 5 |  |  |  |  |  |  |  | 6 |
| power_rule_error |  |  |  |  |  | 1 | 41 |  |  |  |  |  |  |  |  |  |  |
| missing_chain_rule |  |  |  |  |  |  |  | 11 |  |  |  |  |  |  |  |  |  |
| product_rule_error |  |  |  |  |  |  |  |  | 15 |  |  |  |  |  |  |  |  |
| quotient_rule_error |  |  |  |  |  |  |  |  |  | 21 |  |  |  |  |  |  |  |
| trig_derivative_error |  |  |  |  |  |  |  |  |  |  | 18 |  |  |  |  |  |  |
| exp_log_error |  |  |  |  |  | 1 |  |  |  |  |  | 15 |  |  |  |  |  |
| integration_error |  |  |  |  |  | 2 |  |  |  |  |  |  | 59 |  |  |  |  |
| invalid_equation_step | 2 |  |  |  |  |  |  |  |  |  |  |  |  | 79 |  |  |  |
| lost_solution |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 11 |  |  |
| extraneous_solution |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 1 |  |

`none` means the engine returned no diagnosis.

Most frequent confusions (true -> predicted): `arithmetic_slip` -> `dropped_term` (7); `dropped_term` -> `unknown` (6); `sign_error` -> `arithmetic_slip` (5); `dropped_term` -> `product_rule_error` (5); `fraction_error` -> `unknown` (4); `dropped_term` -> `arithmetic_slip` (3).

### Examples of failures

**Right line, wrong diagnosis** (`case-0250`, problem `deriv-product-02`, operator `drop_term`)

```
  0: log(x)*d/dx(x)
```
- ground truth: first error at line 0, type `dropped_term`
- engine said: status `incorrect`, first error at 0, type `product_rule_error`, hint: "Look at the two pieces of x ln(x)."

## Hand-written realistic attempts

273 cases: 168 error, 78 correct, 27 incomplete.

| Metric | Line Three | Final-answer-only baseline |
|---|---|---|
| Wrong solutions detected | 100.0% | 100.0% |
| First wrong line located exactly | 100.0% | 76.8% |
| Mistake type named correctly | 79.2% | 0% (cannot diagnose) |
| Type correct given the line was found | 79.2% | n/a |
| Line and type both correct | 79.2% | 0% |
| False alarms on correct solutions | 0.0% | 11.5% |
| Unfinished answers recognised as incomplete | 96.3% | 0.0% |
| Hints that leak the answer (spoiler rate) | 0.00% (0 of 530 hints) | n/a |
| Cases with a line the parser could not read | 0 | n/a |
| Engine exceptions | 0 | n/a |

### What diagnosis adds

With diagnosis switched off Line Three keeps the same localization (100.0%) but every case would read `unknown` (0% type accuracy). Always guessing the most frequent type (`sign_error`) scores 23.2%, the chance-level reference for the diagnosis row. The final-answer-only baseline cannot localize: it points at the last line, which is right only when the mistake is on the last line.

### Breakdowns (error cases)

**By topic**

| Group | n | Localization | Diagnosis |
|---|---|---|---|
| algebra | 42 | 100.0% | 85.7% |
| derivatives | 58 | 100.0% | 79.3% |
| equations | 43 | 100.0% | 81.4% |
| integrals | 25 | 100.0% | 64.0% |

**By solution style**

| Group | n | Localization | Diagnosis |
|---|---|---|---|
| hand-written | 168 | 100.0% | 79.2% |

**By position of the mistake**

| Group | n | Localization | Diagnosis |
|---|---|---|---|
| first line | 118 | 100.0% | 79.7% |
| later line | 50 | 100.0% | 78.0% |

### Per-type precision and recall

| Type | Support | Predicted | Precision | Recall | F1 |
|---|---|---|---|---|---|
| sign_error | 39 | 33 | 87.9% | 74.4% | 80.6 |
| arithmetic_slip | 15 | 17 | 64.7% | 73.3% | 68.8 |
| distribution_error | 7 | 6 | 83.3% | 71.4% | 76.9 |
| exponent_rule_error | 7 | 7 | 100.0% | 100.0% | 100.0 |
| fraction_error | 7 | 4 | 75.0% | 42.9% | 54.5 |
| dropped_term | 9 | 6 | 100.0% | 66.7% | 80.0 |
| power_rule_error | 7 | 9 | 77.8% | 100.0% | 87.5 |
| missing_chain_rule | 12 | 9 | 100.0% | 75.0% | 85.7 |
| product_rule_error | 7 | 8 | 75.0% | 85.7% | 80.0 |
| quotient_rule_error | 8 | 8 | 87.5% | 87.5% | 87.5 |
| trig_derivative_error | 7 | 8 | 87.5% | 100.0% | 93.3 |
| exp_log_error | 6 | 7 | 57.1% | 66.7% | 61.5 |
| integration_error | 18 | 18 | 77.8% | 77.8% | 77.8 |
| invalid_equation_step | 4 | 4 | 75.0% | 75.0% | 75.0 |
| lost_solution | 10 | 10 | 100.0% | 100.0% | 100.0 |
| extraneous_solution | 5 | 5 | 100.0% | 100.0% | 100.0 |

Precision counts predictions of a type over all error cases of this set; n/a means the type was never predicted or has no support.

### Confusion matrix (rows: true type, columns: predicted)

| true \ predicted | sign_error | arithmetic_slip | distribution_error | exponent_rule_error | fraction_error | dropped_term | power_rule_error | missing_chain_rule | product_rule_error | quotient_rule_error | trig_derivative_error | exp_log_error | integration_error | invalid_equation_step | lost_solution | extraneous_solution | unknown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sign_error | 29 | 3 |  |  |  |  | 2 |  |  | 1 | 1 |  | 3 |  |  |  |  |
| arithmetic_slip | 1 | 11 |  |  | 1 |  |  |  |  |  |  |  | 1 | 1 |  |  |  |
| distribution_error | 1 | 1 | 5 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| exponent_rule_error |  |  |  | 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| fraction_error | 1 | 1 | 1 |  | 3 |  |  |  |  |  |  |  |  |  |  |  | 1 |
| dropped_term |  |  |  |  |  | 6 |  |  | 2 |  |  |  |  |  |  |  | 1 |
| power_rule_error |  |  |  |  |  |  | 7 |  |  |  |  |  |  |  |  |  |  |
| missing_chain_rule |  |  |  |  |  |  |  | 9 |  |  |  | 3 |  |  |  |  |  |
| product_rule_error |  |  |  |  |  |  |  |  | 6 |  |  |  |  |  |  |  | 1 |
| quotient_rule_error | 1 |  |  |  |  |  |  |  |  | 7 |  |  |  |  |  |  |  |
| trig_derivative_error |  |  |  |  |  |  |  |  |  |  | 7 |  |  |  |  |  |  |
| exp_log_error |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  | 2 |
| integration_error |  |  |  |  |  |  |  |  |  |  |  |  | 14 |  |  |  | 4 |
| invalid_equation_step |  | 1 |  |  |  |  |  |  |  |  |  |  |  | 3 |  |  |  |
| lost_solution |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 10 |  |  |
| extraneous_solution |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |

`none` means the engine returned no diagnosis.

Most frequent confusions (true -> predicted): `integration_error` -> `unknown` (4); `sign_error` -> `integration_error` (3); `sign_error` -> `arithmetic_slip` (3); `missing_chain_rule` -> `exp_log_error` (3); `sign_error` -> `power_rule_error` (2); `exp_log_error` -> `unknown` (2).

### Examples of failures

**Right line, wrong diagnosis** (`real-148`, problem `deriv-combo-02`, operator `None`)

```
  0: cos(x) * (-sin(2x))
```
- ground truth: first error at line 0, type `product_rule_error`
- engine said: status `incorrect`, first error at 0, type `unknown`, hint: "Compare your line with the problem, sin(x) cos(2x), one part at a time."

**False alarm or missed unfinished answer** (`rn-097`, problem `int-power-01`, operator `None`)

```
  0: 6x³/3 − 4x²/2 + 5x + C
```
- ground truth: first error at line None, type `None`
- engine said: status `correct`, first error at None, type `None`

## Latency

Wall-clock time of one `check_solution` call in native CPython (not Pyodide), over 927 calls: p50 48.5 ms, p95 102.0 ms, max 225.1 ms. The contract budget is 1500 ms per check in Pyodide, which is several times slower than native, so treat these as a lower bound.

## Charts

![localization](localization.png)

![per type](per_type.png)

![latency](latency.png)

![confusion](confusion.png)

## Threats to validity and honest caveats

- **Synthetic errors are not student errors.** Mutation operators produce clean, single-site slips. Real students make messier mistakes (several slips at once, nonstandard notation), so synthetic accuracy is an upper-bound style estimate; compare it with the hand-written set.
- **Same author for bank, mutations, hand-written cases and engine.** There is no independent annotator. Operator rules and engine heuristics may share blind spots, so agreement can be inflated.
- **Label ambiguity.** The same wrong line can come from different slips. Removing a term from one side of an equation is labelled `invalid_equation_step` here (an operation applied to one side only) but a diagnoser can defensibly call it `dropped_term`; likewise `x = 4 or x = -3` for `x^2 = 9` can be read as an arithmetic slip or an unbalanced step. The per-operator table shows where labels are most contestable. Sign flips are only seeded in algebra and equation lines because inside a derivative they are trig or exponent slips.
- **Small support for some types.** `lost_solution` and `extraneous_solution` come from three bank problems in total, so their per-type numbers have wide uncertainty and should not be read as precise.
- **Localization is easier than it looks.** Every case has exactly one seeded mistake and every earlier line is correct, so a perfect localizer is possible; multi-mistake solutions are not covered.
- **Latency** is measured on one laptop in native CPython, not in Pyodide in a browser.
- **Spoiler check** uses the engine's own `spoiler_check`; it measures leakage as the engine defines it, not as a human would judge it.
