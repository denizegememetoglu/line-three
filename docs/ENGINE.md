# Line Three engine

Pure Python (stdlib + SymPy + mpmath), runs unchanged in CPython 3.12 and Pyodide 314.0.8 (SymPy 1.14.0).
Public API: `engine/line_three_engine/api.py`, shapes in `docs/CONTRACT.md`. The API never raises.

## Modules

| file | role |
| --- | --- |
| `parse.py` | canonical student-notation parser |
| `numeric.py` | sample points, mpmath evaluation, vector helpers, `equal()` |
| `forms.py` | expanded / factored / simplified form checks |
| `problem.py` | problem loading, "is the last line a finished answer" |
| `equations.py` | solution lists (`x = 2 or x = -3`, `±`, `no solution`), real solution sets |
| `diagnose.py` | error injection (derivative, integral) and algebra hypotheses |
| `edits.py` | single-edit search on the line as written (one number, one sign, one missing term) |
| `hints.py` | label, explanation and three hints for a wrong line, plus the incomplete and unreadable hints |
| `reading.py` | cuts the student's written line into terms, brackets and sides, so feedback can quote their own pieces |
| `spoiler.py`, `printer.py` | spoiler guard, student-notation printer |
| `check.py` | step loop and result assembly |

## Input conventions added by the engine (parse.py)

- Names are split before parsing, longest match first: `6xcos(3x^2)` is `6 x cos(3x^2)`, `xsinx` is `x sin(x)`, `2sinxcosx` is `2 sin(x) cos(x)`, `arcsinx` is `asin(x)`, `lnx`, `sqrtx`, `expx`. Upper case function names are accepted.
- A function name without brackets takes the number/variable/power run right after it and stops at `+`, `-`, `*`, `/` or the next function: `sin2x` and `sin 2x` are `sin(2x)`, `sin3x^2` is `sin(3x^2)` (so `sinx^2` is `sin(x^2)`; write `sin^2 x` or `sin(x)^2` for the square), `sin x cos x` is `sin(x) cos(x)`, `ln x^2` is `ln(x^2)`.
- Unknown words are rejected instead of multiplied letter by letter: `I don't recognize 'wrong'. Use x as the variable.`; a single foreign letter gives `This problem only uses the variable x, not 'y'.`
- `|u|` is `abs(u)` (`3ln|x|`); in integral problems a lowercase `c` is the constant.
- Line prefixes are stripped (check.py): a leading `=`, labels such as `f'(x) =`, `y' =`, `dy/dx =`, `F(x) =`, `∫...dx =`, and a left side that restates the problem (`d/dx(sin(3x^2)) =` for derivatives, the problem expression for simplify/expand/factor). Any other equation inside a non-solve line is an input error.
- Solution lines: `x = 2 or x = -3`, `x = 2, 3`, `x = ±3`, `no solution`, and zero-product lines such as `x - 1 = 0 or x + 2 = 0`. Final roots with an unsimplified radical or reducible fraction (`(4 ± √12)/2`) are `incomplete`; reducible integer coefficients in a correct integral (`6x^3/3`) give the note `simplify_coefficients`.

## Checking per type

- simplify / expand / factor: every line must equal the problem expression. Last line must be in the asked form, otherwise `incomplete`. Expanded: no product or power of a sum, like terms combined. Factored: every base irreducible over the rationals, no content left inside brackets, factor multiset equal to `sympy.factor`. Simplified: not more complex than the input, no obvious like terms or cancellation, within 1.5x the best of cancel/trigsimp/factor (lenient on taste).
- derivative: leading lines equal to the expression or `d/dx(expr)` are `restatement`. Every other line must equal `diff(expr)` after `doit()`, so unevaluated pieces are fine. A bare restatement as the final line is checked as an answer (it is wrong). Final line with a `d/dx` left is `incomplete`.
- integral: each line is a candidate antiderivative, valid if its derivative equals the integrand (`C` is a constant). A line equal to the integrand is invalid. Missing `+ C` on the last line gives the note `missing_constant`, status stays `correct`.
- solve: each line is an equation or a solution list. Real solution sets (`solveset` over the reals, poles excluded) are compared with the original equation's. Equation lines that are a constant multiple of the original skip solving. Lost roots: `lost_solution`. A listed value that is not a solution: `extraneous_solution`. Anything else: `invalid_equation_step`, refined to sign/dropped/arithmetic/distribution slips when one algebra slip explains it. Design choice: an intermediate equation line that only gains roots (squaring, clearing denominators) is accepted with the note `check_roots`; only a solution list can be flagged extraneous. Last line must be a solution list (or `no solution`), else `incomplete`. Solving is only attempted for polynomial, rational, radical and simple transcendental equations (arguments linear in x, no mixing with polynomial parts); otherwise the line is accepted with an `unverified` note.

Blank lines are ignored (`not_checked`). Lines after the first error are `not_checked`. A line like `f'(x) = 2x` or `= 2x` is read as its right side.

## Equivalence

`numeric.equal`: deterministic sample points (24 candidates across several ranges, positive-biased when log/sqrt/fractional powers occur), evaluated with mpmath, complex or non-finite points skipped, at least 4 usable points, relative tolerance 1e-7. A clear counterexample on fewer points still returns "different". If too few points are usable, bounded symbolic fallbacks (expand, cancel, trigsimp, simplify on small expressions). `simplify` is never run on big expressions. Unevaluated derivatives are evaluated with a real variable so `abs` works.

## Diagnosis heuristics

| type | test |
| --- | --- |
| power_rule_error, missing_chain_rule, product_rule_error, quotient_rule_error, trig_derivative_error, exp_log_error | error injection: a small differentiator returns the correct derivative plus every variant with exactly one slip (exponent kept, coefficient dropped, inner derivative missing, f'g', one product term, swapped or unsquared quotient, wrong trig sign, e^u without u', ln' variants); the line is matched numerically against the variants |
| integration_error | same for antiderivatives, compared up to a constant (no division by n+1, missing 1/a, sign of sin/cos, constant not integrated); fallback: differentiate the line and apply the algebra tests to the integrand |
| sign_error | whole line negated, or one additive term negated (difference equals minus twice the term) |
| dropped_term | difference equals minus one term, or a factor missing |
| distribution_error | factor distributed to one term only, `(a+b)^n` as `a^n+b^n` |
| exponent_rule_error | `x^a x^b` as `x^(ab)`, `(x^a)^b` as `x^(a+b)`, `x^a + x^b` as `x^(a+b)` |
| fraction_error | `a/b + c/d` as `(a+c)/(b+d)`, cancelling a term across a sum |
| arithmetic_slip | difference is a nonzero constant, one coefficient off, or a constant factor off |
| equation types | solution-set comparison, see above |
| unknown | nothing matched |

Order for algebra: whole-line sign, term sign, structural rewrites, dropped term, dropped factor, single-edit search, arithmetic fallbacks, two-slip fallback. Rule injection runs first when no evaluated previous line exists, otherwise algebra against the previous line runs first.

## Feedback text

`hints.compose(problem, diag, scene)` writes all texts for one wrong line. The scene is the wrong line as written, the line it follows from (or the problem) and the problem text.

| text | job | example for `3x + 6 - 2x - 2` after `3x + 6 - 2(x - 1)` |
| --- | --- | --- |
| label | name the slip in plain words | A plus or minus flipped |
| explanation | the idea that slipped | The minus in front of the bracket belongs to everything inside it. |
| hint 1 | where to look | Look at the step where you opened `-2(x - 1)`. |
| hint 2 | the rule, with other numbers | `-5(x - 4)` becomes `-5x + 20`, because minus times minus gives plus. |
| hint 3 | their exact piece, as a question | What does `-2` do to the `-1` inside `(x - 1)`? |

Rules:

- One builder per mistake type. The diagnosis `site` picks a variant, but what the line actually looks like decides (value list, factorised line, bracket in the line above, function in the problem).
- Quotes are cut from the student's own string (`reading.py`); SymPy only decides which piece a quote should be.
- Answer lists are checked by putting the values back ("does it give zero?"), antiderivatives by taking the derivative. Neither needs the right value in the text.
- Examples come in several number variants. Ones that share numbers with the student's work are tried last.
- Every text passes `gives_away`: `spoiler_check`, then no quoted span may be a term of the corrected line that the student has not written (also inside an example), a solution value written as `x = value`, or a right answer with something extra or with its sign flipped. A dropped term may not be quoted at all. A failing variant falls back to the next one, then to "the line above" / "your line" instead of the quote, then to a neutral sentence.
- Confidence below 0.6, `unknown`, and a `dropped_term` where both lines have the same kinds of part get the neutral ladder, which names no cause.
- Level 3 may quote a wrong value or a source bracket. It never says what should replace it.

Known limits: the quotient rule, trig derivative and "where does it come from" sign ladders name the rule and the place but cannot say which part of the line is off. A quoted piece can show up in the engine's spelling (`x^2 x^3`) when the student wrote it across two factors.

## Spoiler guard

`spoiler_check(problem, text)` extracts candidates from backticks, `$...$` and runs of math-looking tokens (with `or`/`and` joiners), parses them and flags: derivative equal to the full derivative, an antiderivative of the integrand, a finished-form expression equal to the answer (not the problem's own form), a solution list equal to the full solution set. Fragments such as `6x` or `x = 2` for a two-root problem are not spoilers.

## Performance

CPython warm: typically 10 to 120 ms per check, up to about 400 ms for radical equations. Pyodide 314.0.8 (Python 3.14.2) loads SymPy 1.14.0 and gives identical results to CPython on all tested cases; warm checks 20 to 70 ms (up to about 1.3 s for a radical solve on a loaded laptop), first check about 0.9 s, cold start 22 to 27 s (engine import about 13 s, mostly SymPy).

## Known limitations

- Trig equations with infinitely many solutions are not compared; such lines are accepted with an `unverified` note.
- Numeric equivalence can in principle accept expressions that agree at all samples but differ elsewhere (pathological only). Branch-cut differences (`ln(x^2)` vs `2 ln(x)`) are decided on the real points where both sides are defined.
- Integration by substitution or by parts is checked (derivative test) but has no rule-level diagnosis; it falls back to algebra tests or `unknown`.
- Two slips in one line are reported as the dominant one (a sign before a number) with confidence 0.4; three or more slips are still `unknown`.
- Simplify "finished" is a heuristic; taste varies.
- Definite integrals, limits, inequalities and systems are not supported.


## Diagnosis in engine 1.1

Everything below is a general test on the written line, nothing refers to problems or exact strings.

| addition | what it does |
| --- | --- |
| single-edit search (`edits.py`) | the student's line is read as an unevaluated tree and compiled once with a parameter for every number, every term of every sum and every sum as a whole. For each parameter we ask whether one change (number replaced, term negated, term inserted) makes the line equal to the previous line (expressions) or keep every earlier root (equations). Sign beats number beats missing term. A missing term whose monomial is still present in the line is read as a wrong coefficient (arithmetic), not a lost term. |
| two slips | if no single edit explains the line, one candidate edit is undone and the search runs again; the dominant slip (sign before number) is reported with confidence 0.4 instead of `unknown`. |
| expansion slips | products of sums multiplied out with one product missing (dropped term) or only first and last multiplied (distribution); `(a+b)/c` written as `a/c + b` (distribution for a numeric `c`, fraction for an expression); `x^m / x^n` written as `x^(m/n)`. |
| derivative arbitration | the rule hypothesis (error injection against the original problem) and the algebra hypothesis (against the previous line) are both computed. A rule slip wins over a generic sign/arithmetic/structural explanation; if the previous line is half evaluated and the new line equals it minus one term, it is a dropped term. New variants: `u e^(u-1)` without the inner derivative, `ln` variants with inner derivative missing. |
| integral variants | constant multiple of the integrand (scale), a term copied without integrating it, sine and cosine swapped. |
| equation value slips | a solution list with one value wrong (sign flip or another number), a repeated value (a root that was changed into its neighbour), `a x = k` turned into `x = k` (one side divided), one term removed from one side, one side scaled by a whole number, one sign or number of an equation changed so that all earlier roots are kept. Lost solutions are only reported when no such one-sided slip explains the line. |
| `parse_solve_line` fix | `2x - 6 = x` is an equation, no longer the solution list `x = 2x - 6`. |
