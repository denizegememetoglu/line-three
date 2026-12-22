# Hand-written set: findings

Engine `line-three-engine` 1.0.0 (sympy 1.14.0), run with `eval/.venv/bin/python eval/run_eval.py --workers 2`.
`eval/real_cases.jsonl` has 273 cases in two parts, reported separately here (the combined number is the
"Hand-written realistic attempts" section of `eval/results/report.md`).

| part | cases | error cases | detected | first wrong line right | type right (strict) | type right (label or `alt_types`) | correct cases flagged | incomplete found |
|---|---|---|---|---|---|---|---|---|
| original (`real-001..176`) | 176 | 128 | 128 | 128 | 85 (66.4%) | 85 | 0 / 32 | 16 / 16 |
| notation extension (`rn-001..097`, `"set": "notation"`) | 97 | 40 | 38 | 38 | 28 (70.0%) | 31 | 2 / 46 | 9 / 11 |

The extension (`eval/real_cases_notation.py`) is messy-but-valid notation: no-space products (`6xcos(3x^2)`, `2xsinx`,
`cosxcos2x`), `sinx`/`lnx` without brackets, `f'(x) =`, `y' =`, `dy/dx =` prefixes, `²` `³` `√` `·` `−`, `x^-2`,
`x = -2, 1/2`, `x = 0, ±2`, `x = +-3`, restated problems, repeated and skipped lines, plus wrong attempts in the same
notation. Its labels are verified with an independent tokenizer plus SymPy (not mlib, not the engine). The engine's
own parser is used only as a second opinion; every line it rejects or misreads carries a `parser_notes` field.
Of the 97 extension cases, 21 have parser notes: 17 for the prefixes (`parse_math` rejects `f'(x) =`, `y' =`, `dy/dx =`
by itself, but the engine layer strips them, all of those cases are handled) and 4 real problems below.
Everything else (no-space products, `sinx`, `²`, `√`, `·`, `−`, `x^-2`, `±`, `+-`, comma lists) is read correctly.

Cases listed below are in `eval/real_cases.jsonl` under the given id.

## A. False alarms and misses on correct or unfinished work

1. **rn-025** `int-log-01`, steps `["3ln|x| + x^2 + C"]` (correct, the textbook form). Engine: `unparseable`, "unsupported characters". Should: `correct`. Absolute-value bars are not accepted by the parser (`abs(x)` is).
2. **rn-026** `int-exp-01`, steps `["(4/3)e^(3x) + c"]` (correct, lowercase constant). Engine: `unparseable`, "This problem only uses the variable x, not 'c'." Should: `correct` (optionally a note), since `c` is the usual typo for `C`.
3. **rn-094** `eq-quad-04`, steps `["x = (4 ± √20)/2"]` (valid but not simplified). Engine: `correct`. Should: `incomplete` (the reference puts the same line in the middle, `√20` is not simplified, and the isolation test passes only because `x` is alone on the left).
4. **rn-097** `int-power-01`, steps `["6x³/3 − 4x²/2 + 5x + C"]` (valid, coefficients not reduced; debatable). Engine: `correct`. Should: `incomplete`, to match the reference solution where this line is an intermediate step. Same behaviour as the unfinished-integral cases the original set avoids.

## B. Wrong localization (error not found at the labelled line)

5. **rn-068** `int-log-01`, `["3ln|x| + x^2/2 + C"]`, wrong on line 0 (integral of 2x as x²/2). Engine: `unparseable` at line 0, no diagnosis. Should: `incorrect`, index 0, `integration_error` (same `|x|` cause as 1).
6. **rn-070** `int-exp-01`, `["4e^(3x) + c"]`, wrong on line 0 (forgot to divide by 3). Engine: `unparseable` at line 0, no diagnosis. Should: `incorrect`, index 0, `integration_error` (same lowercase `c` cause as 2).

These are the only two localization misses on the 273 cases; in the original 176 every first wrong line was found.

## C. Wrong or missing type (line is right, label is not)

7. **rn-064** `deriv-trig-01`, `["4sec(4x)tan(4x)"]`. Engine: `unknown`. Should: `trig_derivative_error` (derivative of tan written as sec·tan).
8. **rn-071** `int-power-01`, `["6x³ - 4x² + 5x + C"]` (did not divide by the new exponent). Engine: `unknown`. Should: `integration_error`. The same pattern is `unknown` in `real-158`, `real-159`, `real-160`, `real-161`, `real-164`, `real-175` (seven antiderivative slips in all).
9. **rn-066** `deriv-power-01`, `["f'(x) = 5x^4 - 6x^2 + 4x"]` (exponent not lowered on -3x² and 4x). Engine: `unknown`. Should: `power_rule_error`.
10. **rn-083** `alg-factor-02`, `["(2x−5)(2x−5)"]` (also `real-033`, `real-036`, `real-046`, `real-049`, `real-050`, `real-043`). Engine: `unknown`. Should: `sign_error` (both factors minus). Wrong factored forms never get a type; six of the original cases show the same.
11. **rn-082** `alg-simplify-06`, `["4x³/(2x) - 2x²/(2x)", "2x³ - x²"]`, wrong at index 1 (also `real-008`, `real-017`, `real-030`). Engine: `unknown`. Should: `exponent_rule_error` (x³/x written as x³). Rational simplifications with a wrong exponent are not diagnosed.
12. **rn-060** `deriv-chain-03`, `["dy/dx = 1/(x²+1)"]` and **rn-062** `deriv-exp-01`, `["y' = 5e^(2x)"]`. Engine: `exp_log_error` with the explanation "the inner derivative ... is missing". Label was `missing_chain_rule`. Contestable: `CONTRACT.md` lists `d/dx e^(2x) → e^(2x)` under `exp_log_error`, so both are recorded in `alt_types`; the engine's explanation is right, the type name is the one a teacher would likely not choose (the original `real-133` has the same disagreement).
13. **rn-078** `eq-quad-04`, `["x = (4 ± √(16-4))/2"]` (sign of the discriminant). Engine: `invalid_equation_step` ("This step changed the equation"). Should: `sign_error`. The line is the first line, there is no previous equation it could have changed; the same label appears for `real-079`, `real-080`, `real-076`, `real-069`, where it should be `sign_error` or `arithmetic_slip`.
14. **real-088** `eq-quad-06`, `["x^3 - 4x = 0", "x(x^2 - 4) = 0", "x(x + 2)(x + 2) = 0", "x = 0 or x = -2"]`, wrong at index 2 (the factorisation of x²−4 has the wrong sign). Engine: index 2 correct, type `lost_solution` ("fewer solutions"). Should: `sign_error`. Contestable because the solution set really shrinks, but the cause is a factoring slip, not a dropped root. Note the engine marks lines 0 and 1 as `restatement`.
15. **rn-056** `deriv-product-01`, `["2xsinx - x²cosx"]`; **rn-065** `deriv-power-02`, `["12x³ + 1/x²"]`; also `real-107`, `real-157`, `real-173`, `real-174`. Engine: `trig_derivative_error`, `power_rule_error`, `power_rule_error`, `integration_error`, `integration_error`. Label was `sign_error`. Contestable (recorded in `alt_types` where the rule-specific type is defensible); the engine always prefers the rule-specific type over a bare sign slip, even when the only change from the correct line is one flipped sign.

## Summary

* Notation is not the engine's weak spot: only `|x|` and lowercase `c` break it (items 1, 2, 5, 6).
* Type naming is: about one third of the wrong attempts get the wrong type, and the largest group is `unknown` for plain antiderivative, power-rule, factoring and exponent slips (items 7 to 11).
* Unfinished integrals and unsimplified radical forms pass as `correct` (items 3, 4).
* Not counted above: every hint was spoiler-free in this run, `final_status` was right on every other case, and the longest check took under 0.7 s.
