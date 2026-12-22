"""Feedback words: label, explanation and a three step hint ladder about the student's own line.

Ladder, from least to most specific:

* explanation: the idea that slipped, in plain words;
* hint 1: where to look;
* hint 2: the rule as a tiny example with different numbers;
* hint 3: the exact piece of their work, asked as a question.

Maths is wrapped in backticks. Nothing here may state the corrected term, the corrected
line or the answer: every text is checked (``safe``) and replaced by a neutral one if it
would. A low confidence diagnosis never names a cause.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

import sympy as sp

from . import numeric as nm
from . import reading as rd
from .diagnose import Diag
from .spoiler import spoiler_check

LOW_CONFIDENCE = 0.6
UNSURE_LABEL = "This line does not follow"

LABELS = {
    "sign_error": "A plus or minus flipped",
    "arithmetic_slip": "A number went wrong",
    "distribution_error": "Bracket only partly multiplied",
    "exponent_rule_error": "Powers joined the wrong way",
    "fraction_error": "A fraction step went wrong",
    "dropped_term": "Something went missing",
    "power_rule_error": "Derivative of a power",
    "missing_chain_rule": "The inside was forgotten",
    "product_rule_error": "Derivative of a multiplication",
    "quotient_rule_error": "Derivative of a fraction",
    "trig_derivative_error": "Derivative of a trig function",
    "exp_log_error": "Derivative of e or ln",
    "integration_error": "Going back from a derivative",
    "invalid_equation_step": "The two sides lost balance",
    "lost_solution": "An answer went missing",
    "extraneous_solution": "An answer that does not work",
    "unknown": UNSURE_LABEL,
}


@dataclass
class Scene:
    """What the student wrote around the wrong line."""
    ptype: str
    var: str
    line: str                  # the wrong line, labels like f'(x) = removed
    above: str                 # the line it follows from, or the problem
    from_problem: bool
    problem: str = ""          # the problem expression or equation

    @property
    def equation(self) -> str:
        return self.problem if self.ptype == "solve" else ""


@dataclass
class Words:
    label: str
    explanation: str
    hints: List[str] = field(default_factory=list)


def q(s: str) -> str:
    return f"`{s.strip()}`"


def bare(s: str) -> str:
    """A bracket without its own outer parentheses."""
    s = s.strip()
    return s[1:-1].strip() if s.startswith("(") and s.endswith(")") else s


class Ctx:
    """A scene plus the facts the ladders share."""

    def __init__(self, d: Diag, sc: Scene):
        self.d, self.sc = d, sc
        self.var = sc.var
        self.line, self.above = sc.line.strip(), sc.above.strip()
        self.up = "the problem" if sc.from_problem else "the line above"
        self.Up = self.up[0].upper() + self.up[1:]
        self.is_eq = sc.ptype == "solve"
        self.line_is_list = self.is_eq and is_value_list(self.line, sc.var)
        self.above_is_list = self.is_eq and is_value_list(self.above, sc.var)
        self.used = rd.numbers(self.line, self.above, sc.equation)

    # -- quoting -------------------------------------------------------
    def written(self, printed: str) -> str:
        """The student's own spelling of a piece the engine printed, if it is in their work."""
        want = rd.value(printed, self.var)
        if printed.replace(" ", "") in self.above.replace(" ", ""):
            return printed
        squash = re.sub(r"[\s*]+", "", printed)
        for src in (self.above, self.line):
            cands = []
            for side in rd.sides(src):
                for t in rd.terms(side):
                    cands.append(t)
                    cands.extend(b.text for b in rd.brackets(t))
                    cands.extend(bare(b.text) for b in rd.brackets(t))
            for c in cands:
                if re.sub(r"[\s*]+", "", c) == squash:
                    return c
            if want is not None:
                for c in cands:
                    v = rd.value(c, self.var)
                    if v is not None and v == want:
                        return c
                # 2x * x^2 for the printed x x^2
                if src is self.above and self.d.type == "exponent_rule_error":
                    for c in cands:
                        v = rd.value(c, self.var)
                        if v is not None and want.free_symbols and (v / want).is_Integer:
                            return c
        return printed

    def focus(self) -> str:
        piece = self.written(self.d.focus) if self.d.focus else self.line
        return re.sub(r"^1\s*\*\s*", "", piece)

    def pick(self, *variants: str) -> Tuple[str, ...]:
        """Example variants, those with numbers the student is not using first."""
        return tuple(sorted(variants, key=lambda v: bool((rd.numbers(v) - {"0", "1", "2"}) & self.used)))

    # -- shape of the step ---------------------------------------------
    def rebuilt(self) -> bool:
        """The line writes things as brackets multiplied together, so multiplying out checks it."""
        return (not self.is_eq and self.sc.ptype == "factor" and bool(rd.all_brackets(self.line)))

    # -- comparing the two lines ---------------------------------------
    def changed(self) -> list:
        """Monomials whose coefficient differs between the line above and the wrong line."""
        if self.line_is_list or self.above_is_list:
            return []
        a = rd.parts(rd.side_value(self.above, self.var))
        b = rd.parts(rd.side_value(self.line, self.var))
        return [m for m in {*a, *b} if a.get(m, 0) != b.get(m, 0)]

    def terms_with(self, src: str, mono) -> List[str]:
        out = []
        for side in rd.sides(src):
            for t in rd.terms(side):
                v = rd.value(t, self.var)
                if v is not None and mono in rd.parts(v):
                    out.append(t)
        return out

    def sources(self, mono) -> List[str]:
        """Parts of the line above that feed one monomial, when the line has parts to tell apart."""
        if sum(len(rd.terms(side)) for side in rd.sides(self.above)) < 2:
            return []
        return self.terms_with(self.above, mono)

    def odd_term(self) -> Optional[Tuple[str, object]]:
        """A term of the wrong line that does not match the line above."""
        for m in self.changed():
            here = self.terms_with(self.line, m)
            if here:
                return here[-1], m
        return None

    def opened_bracket(self) -> Optional[Tuple[rd.Bracket, str]]:
        """(bracket from the line above, inner term) whose product came out wrong."""
        changed = self.changed()
        mine = [rd.parts(rd.value(t, self.var)) for side in rd.sides(self.line) for t in rd.terms(side)]
        found = []
        for b in rd.all_brackets(self.above):
            if b.after or not b.outer or "(" in b.outer:
                continue
            o = rd.value("-1" if b.outer == "-" else b.outer, self.var)
            if o is None:
                continue
            for t in b.inner:
                v = rd.value(t, self.var)
                product = {} if v is None else rd.parts(o * v)
                # a product the student wrote correctly is not where the slip is
                if any(m in changed for m in product) and product not in mine:
                    found.append((b, t))
        if not found:
            return None
        # the constant inside is where signs and factors are lost most often
        for b, t in found:
            if rd.value(t, self.var) is not None and not rd.value(t, self.var).free_symbols:
                return b, t
        return found[-1]


def is_value_list(s: str, var: str) -> bool:
    if re.search(r"no\s+(real\s+)?solution", s, re.I):
        return True
    pieces = [p for p in re.split(r"\s*(?:\bor\b|\band\b|,)\s*", s) if p.strip()]
    if not pieces:
        return False
    first = pieces[0].split("=")
    if len(first) != 2 or first[0].strip() != var:
        return False
    rhs = first[1]
    return var not in re.sub(r"sqrt", "", rhs)


def list_values(c: Ctx) -> List[str]:
    out = []
    for p in re.split(r"\s*(?:\bor\b|\band\b|,)\s*", c.line):
        v = p.split("=")[-1].strip()
        if v and v not in out:
            out.append(v)
    return out


def shown(values: Sequence[str]) -> str:
    items = [q(v) for v in values]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# ---------------------------------------------------------------- shared ladders


def check_values(c: Ctx, expl: str, values: Sequence[str], equation: str) -> Tuple[str, str, str, str]:
    """For a list of answers: put them back and see. Never says which value is right."""
    one = values[0] if len(values) == 1 else None
    h3 = (f"Put {q(one)} in place of {q(c.var)} in {q(equation)}. Do both sides come out the same?" if one else
          f"Put {shown(values[:3])} into {q(equation)} one at a time. Does each one make both sides equal?")
    ex = c.pick("To test `x = 5` in `x + 4 = 9`, work out `5 + 4` and compare it with `9`.",
                "To test `x = 8` in `x + 5 = 13`, work out `8 + 5` and compare it with `13`.",
                "To test `x = 6` in `x + 7 = 13`, work out `6 + 7` and compare it with `13`.")
    return (expl, f"Test what you wrote in {q(equation)}.", ex, h3)


# ---------------------------------------------------------------- one ladder per mistake


def sign_error(c: Ctx):
    site, focus = c.d.site, c.focus()
    if c.sc.ptype == "integral":
        return integral_back(c, "A plus or minus sign does not survive the check of going back.",
                             "`-6x` goes back to `-3x^2`, because the derivative of `-3x^2` is `-6x`.")
    if c.sc.ptype == "derivative":
        if re.search(r"/", c.above) and rd.all_brackets(c.above + " ") and c.line.count("/") == 1:
            return (
                "A plus or minus sign is wrong on the top of your fraction.",
                f"Look at the sign that joins the two parts on top of {q(c.line)}.",
                c.pick("The top for `x^5/(x + 7)` is `5x^4 (x + 7) - x^5 * 1`, in that order with that sign.",
                       "The top for `x^4/(x + 9)` is `4x^3 (x + 9) - x^4 * 1`, in that order with that sign."),
                "Which sign does the fraction rule put between its two top parts, and which one did you write?")
        piece = focus
        return (
            "A plus or minus sign changed while you took the derivative.",
            f"Look at the sign in front of the part that came from {q(piece)}.",
            c.pick("A part keeps the sign it had: `x^5 - x^4` turns into `5x^4 - 4x^3`.",
                   "A part keeps the sign it had: `x^7 - x^6` turns into `7x^6 - 6x^5`."),
            f"What sign stands in front of {q(piece.lstrip('-'))} in {c.up}, and what sign did you give its derivative?")

    if c.line_is_list:
        values = list_values(c)
        facs = [b for b in rd.all_brackets(c.above) if c.var in b.text]
        if facs:
            wrong = values[0]
            return (
                "A bracket and the value that makes it zero often have different signs.",
                f"Look at each bracket in {q(c.above)} on its own.",
                c.pick("`(x + 7)` is zero when `x = -7`, because `-7 + 7` is `0`.",
                       "`(x + 9)` is zero when `x = -9`, because `-9 + 9` is `0`."),
                f"Put {q(wrong)} into {q(facs[0].text)}. Does it give zero?")
        return check_values(c, "A plus or minus sign is wrong in one of your values.", values, c.above)

    if c.is_eq and rd.sides(c.line)[-1] == "0" and rd.all_brackets(c.line):
        b = rd.all_brackets(c.line)
        pair = rd.sides(c.line)[0]
        return (
            "A sign inside one of your brackets does not fit the line above.",
            f"Multiply {q(pair)} back out and compare it with {q(c.above)}.",
            c.pick("`(x + 5)(x - 3)` gives `x^2 + 2x - 15`, so both signs matter.",
                   "`(x + 7)(x - 4)` gives `x^2 + 3x - 28`, so both signs matter."),
            f"Which sign inside {q(b[-1].text)} gives a different result when you multiply it out?")

    ob = c.opened_bracket()
    if ob:
        b, inner = ob
        neg = b.outer.startswith("-")
        front = "the minus" if b.outer == "-" else q(b.outer)
        expl = ("The minus in front of the bracket belongs to everything inside it." if neg else
                "Each sign inside the bracket stays with its own number when you multiply.")
        if b.outer == "-":
            ex = c.pick("`-(x - 4)` becomes `-x + 4`, because both signs inside flip.",
                        "`-(x - 7)` becomes `-x + 7`, because both signs inside flip.",
                        "`-(x - 9)` becomes `-x + 9`, because both signs inside flip.")
        elif neg:
            ex = c.pick("`-5(x - 4)` becomes `-5x + 20`, because minus times minus gives plus.",
                        "`-7(x - 3)` becomes `-7x + 21`, because minus times minus gives plus.",
                        "`-9(x - 6)` becomes `-9x + 54`, because minus times minus gives plus.")
        else:
            ex = c.pick("`5(x - 4)` becomes `5x - 20`, so the minus travels with the `4`.",
                        "`7(x - 3)` becomes `7x - 21`, so the minus travels with the `3`.",
                        "`9(x - 6)` becomes `9x - 54`, so the minus travels with the `6`.")
        return (expl, f"Look at the step where you opened {q(b.term)}.", ex,
                f"What does {front} do to the {q(inner)} inside {q(b.text)}?")

    if c.is_eq:
        moved = _moved_term(c)
        if moved:
            term, side = moved
            return (
                "A number changes its sign when it moves to the other side of the equals sign.",
                f"Look at what moved from the {side} side of {q(c.above)}.",
                c.pick("From `x + 7 = 12` you get `x = 12 - 7`.", "From `x + 9 = 14` you get `x = 14 - 9`.",
                       "From `x + 8 = 19` you get `x = 19 - 8`.", "From `y + 3 = 10` you get `y = 10 - 3`."),
                f"{q(term)} moved across the equals sign. What happened to its sign in your line?")

    if c.rebuilt():
        return (
            "A plus or minus sign inside your brackets does not fit the line above.",
            f"Multiply {q(c.line)} back out and compare it with {q(c.above)}.",
            c.pick("`(x + 5)(x - 3)` gives `x^2 + 2x - 15`, so both signs matter.",
                   "`(x + 7)(x - 4)` gives `x^2 + 3x - 28`, so both signs matter."),
            f"When you multiply {q(c.line)} back out, which sign is different from {q(c.above)}?")
    odd = c.odd_term()
    if odd:
        term, mono = odd
        source = c.sources(mono)
        h3 = (f"Which sign in {q(c.line)} is different from what {q(c.above)} gives?" if term == c.line else
              f"Your line has {q(term)}. Which sign did {shown(source[:2])} start with in {c.up}?" if source else
              f"Your line has {q(term)}. Which part of {c.up} did it come from, and with which sign?")
        return (
            f"A plus or minus sign changed between {q(c.above)} and your line.",
            f"Follow each sign from {q(c.above)} into your line.",
            c.pick("Tidying `9 - 4 + 1` keeps each sign with the number right after it.",
                   "Tidying `8 - 5 + 1` keeps each sign with the number right after it."),
            h3)
    return (
        "A plus or minus sign changed between these two lines.",
        f"Check the signs in your line against {q(c.above)}.",
        c.pick("In `8 - (5 - 3)` the outside minus reaches both `5` and `-3`.",
               "In `9 - (7 - 4)` the outside minus reaches both `7` and `-4`."),
        f"Which sign in {q(focus)} is different from the one you would get working from {c.up}?")


def _moved_term(c: Ctx) -> Optional[Tuple[str, str]]:
    a, b = rd.sides(c.above), rd.sides(c.line)
    if len(a) != 2 or len(b) != 2:
        return None
    for i, side in ((0, "left"), (1, "right")):
        for t in rd.terms(a[i]):
            v = rd.value(t, c.var)
            if v is None:
                continue
            mine = [rd.value(u, c.var) for u in rd.terms(b[i])]
            other = [rd.value(u, c.var) for u in rd.terms(b[1 - i])]
            keys = rd.parts(v).keys()
            before = rd.parts(rd.value(a[1 - i], c.var))
            after = rd.parts(rd.value(b[1 - i], c.var))
            if not any(u is not None and rd.parts(u).keys() == keys for u in mine) and \
                    any(u is not None and rd.parts(u).keys() == keys for u in other) and \
                    any(before.get(m, 0) != after.get(m, 0) for m in keys):
                return t, side
    return None


def distribution_error(c: Ctx):
    over = re.search(r"\)\s*/\s*(\d+)", c.above)
    if over and "±" in c.above:
        n = over.group(1)
        return (
            f"The {q(n)} underneath divides everything on top.",
            f"Look at how you split up the fraction in {c.up}.",
            c.pick("`(14 + 21)/7` is `14/7 + 21/7`.", "`(15 + 20)/5` is `15/5 + 20/5`."),
            f"Did {q(n)} divide every part on top, both times, in your line?")
    if c.d.site == "power" or any(b.after.startswith("^") for b in rd.all_brackets(c.above)):
        b = next((b for b in rd.all_brackets(c.above) if b.after.startswith("^")), None)
        if b:
            whole = b.text + b.after
            return (
                "A bracket with a small `2` means the whole bracket times itself.",
                f"Look at how you opened {q(whole)}.",
                c.pick("`(x + 5)^2` is `(x + 5)(x + 5)`, which gives `x^2 + 5x + 5x + 25`.",
                       "`(x + 7)^2` is `(x + 7)(x + 7)`, which gives `x^2 + 7x + 7x + 49`."),
                f"Write {q(b.text + b.text)}. Which of its four multiplications are missing from your line?")
    div = next((b for b in rd.all_brackets(c.above) if b.after.startswith("/")), None)
    if div and (c.d.site == "div" or not div.outer):
        under = bare(div.after[1:])
        return (
            "When you divide a bracket, every part inside gets divided.",
            f"Look at what {q(under)} did to each part of {q(div.text)}.",
            c.pick("`(15x + 20)/5` becomes `3x + 4`, because both parts are divided by `5`.",
                   "`(14x + 21)/7` becomes `2x + 3`, because both parts are divided by `7`."),
            f"Did {q(under)} divide both {shown(div.inner[:2])}?")
    ob = c.opened_bracket()
    if ob:
        b, inner = ob
        front = "the minus" if b.outer == "-" else q(b.outer)
        return (
            f"The {q(b.outer)} in front of the bracket has to multiply every part inside it.",
            f"Look at how you opened {q(b.term)}.",
            c.pick("`5(x + 4)` becomes `5x + 20`, so the `5` reaches both parts.",
                   "`7(x + 3)` becomes `7x + 21`, so the `7` reaches both parts.",
                   "`9(x + 6)` becomes `9x + 54`, so the `9` reaches both parts."),
            f"What does {front} do to the {q(inner)} inside {q(b.text)}?")
    bs = rd.all_brackets(c.above)
    if len(bs) >= 2:
        pair = bs[0].text + bs[1].text
        return (
            "Two brackets side by side means each part of one multiplies each part of the other.",
            f"Look at how you multiplied out {q(pair)}.",
            c.pick("`(x + 5)(x + 3)` needs four multiplications: `x*x`, `x*3`, `5*x` and `5*3`.",
                   "`(x + 7)(x + 4)` needs four multiplications: `x*x`, `x*4`, `7*x` and `7*4`."),
            f"Which multiplications from {q(pair)} can you find in your line, and which are not there?")
    if bs:
        b = bs[0]
        return (
            "What stands outside a bracket has to reach every part inside it.",
            f"Look at how you opened {q(b.term)}.",
            c.pick("`5(x + 4)` becomes `5x + 20`, so the `5` reaches both parts.",
                   "`7(x + 3)` becomes `7x + 21`, so the `7` reaches both parts."),
            f"Did every part of {q(b.text)} get the same treatment in your line?")
    return (
        "What stands outside a bracket has to reach every part inside it.",
        "Look at the place where you opened a bracket or split a division.",
        c.pick("`5(x + 4)` becomes `5x + 20`, so the `5` reaches both parts.",
               "`7(x + 3)` becomes `7x + 21`, so the `7` reaches both parts."),
        f"In your line {q(c.line)}, which part did not get multiplied or divided?")


def arithmetic_slip(c: Ctx):
    if c.sc.ptype == "integral":
        return integral_back(c, "A number in front of one part is off.",
                             "`10x^4` goes back to `2x^5`, because the derivative of `2x^5` is `10x^4`.")
    if c.line_is_list:
        values = list_values(c)
        if c.d.site == "quad" or "sqrt" in c.line or "±" in c.line:
            src = c.above
            return (
                "A number went wrong while you worked out the values.",
                f"Work through the numbers from {q(src)} once more.",
                c.pick("For `x^2 + 6x + 5 = 0` the part under the root is `36 - 20`.",
                       "For `x^2 + 8x + 7 = 0` the part under the root is `64 - 28`."),
                f"Which number in {q(c.line)} do you get differently when you work it out again?")
        wrong = c.d.focus if c.d.focus in values else None
        return check_values(c, "A number went wrong on the way to your value.",
                            [wrong] if wrong else values, c.above)
    scale = c.d.site == "scale"
    if scale:
        return (
            "Your whole line came out bigger or smaller than it should by the same amount.",
            f"Look for a number you multiplied or divided by between {q(c.above)} and your line.",
            c.pick("`(10x + 15)/5` is `2x + 3`, and the `5` is used once on each part.",
                   "`(14x + 21)/7` is `2x + 3`, and the `7` is used once on each part."),
            f"Which number did you multiply or divide by to get {q(c.line)}, and can you check it?")
    ex = c.pick("`4x + 5x + 7 - 3` becomes `9x + 4`, adding the `x` parts and the plain numbers apart.",
                "`6x + 3x + 8 - 3` becomes `9x + 5`, adding the `x` parts and the plain numbers apart.")
    if c.rebuilt():
        return (
            "One number inside your brackets does not fit the line above.",
            f"Multiply {q(c.line)} back out and compare it with {q(c.above)}.",
            ex,
            f"When you multiply {q(c.line)} back out, which number is different from {q(c.above)}?")
    focus = c.focus()
    odd = c.odd_term()
    if odd and not rd.all_brackets(c.line):
        term, mono = odd
        source = c.sources(mono)
        what = "plain numbers" if mono == 1 else (f"{c.var} parts" if mono == sp.Symbol(c.var) else "numbers")
        opened = [t for t in source if rd.brackets(t)]
        if opened:
            h3 = f"Your line has {q(term)}. What do you get when you multiply out {q(opened[0])} again, slowly?"
        elif len(source) >= 2:
            h3 = f"What do {shown(source[:3])} from {c.up} make together, and does that match your {q(term)}?"
        elif source:
            h3 = f"Your line has {q(term)}. How did you get it from {q(source[0])} in {c.up}?"
        else:
            h3 = f"Your line has {q(term)}. Which numbers from {c.up} did you use to get it?"
        return (f"One of the {what} in your line came out wrong.",
                f"Work out the {what} from {q(c.above)} once more.", ex, h3)
    return (
        "One number in your line does not match the line above.",
        f"Redo the number work that takes you from {q(c.above)} to your line.",
        ex,
        f"Look at {q(focus)} in your line. Which numbers did you use there, and what do they give a second time?")


def nothing_missing(c: Ctx) -> bool:
    """Both lines have the same kinds of part and the new one is no shorter: a number is
    probably wrong, so "a part is missing" would be a guess."""
    if c.sc.ptype not in ("simplify", "expand", "factor"):
        return False
    above, line = rd.parts(rd.value(c.above, c.var)), rd.parts(rd.value(c.line, c.var))
    if not above or above.keys() != line.keys():
        return False
    brackets = rd.all_brackets(c.above)
    if len(brackets) >= 2 or any(b.after.startswith("^") for b in brackets):
        return False          # multiplying out makes repeated parts that really can go missing
    return len(rd.terms(c.line)) >= len(rd.terms(c.above))


def dropped_term(c: Ctx):
    if c.sc.ptype == "integral":
        return (
            "One part of the problem has nothing to show for it in your answer.",
            "Take the derivative of your line and see which part of the problem does not come back.",
            c.pick("For `6x + 7` you need a part for `6x` and another part for `7`.",
                   "For `8x + 5` you need a part for `8x` and another part for `5`."),
            f"Take the derivative of {q(c.line)}. Which part of {q(c.above)} is not there?"
            if c.sc.from_problem else
            f"Take the derivative of {q(c.line)}. Which part of the problem do you not get back?")
    if c.rebuilt():
        return (
            "Your brackets do not give back everything in the line above.",
            f"Multiply {q(c.line)} back out and put it next to {q(c.above)}.",
            c.pick("`5(x^2 + 2x + 3)` gives back `5x^2 + 10x + 15`, with all three parts.",
                   "`7(x^2 + 2x + 3)` gives back `7x^2 + 14x + 21`, with all three parts."),
            f"When you multiply {q(c.line)} back out, which part of {q(c.above)} does not come back?")
    if c.d.site == "factor":
        return (
            "Something that was multiplying the rest has gone from your line.",
            f"Compare what is multiplied together in {q(c.above)} and in your line.",
            c.pick("In `5 * (x + 7)` the `5` stays until you have multiplied it in.",
                   "In `3 * (x + 9)` the `3` stays until you have multiplied it in."),
            f"Which piece that multiplies something in {q(c.above)} can you not find in {q(c.line)}?")
    if c.sc.ptype == "derivative":
        keep = c.pick("Every part gets its own derivative: `x^7 + 5x` turns into `7x^6 + 5`.",
                      "Every part gets its own derivative: `x^9 + 3x` turns into `9x^8 + 3`.",
                      "Every part gets its own derivative: `y^7 + 5y` turns into `7y^6 + 5`.")
    else:
        keep = c.pick("Tidying `5x + 7 + 3x` gives `8x + 7`, and the `7` stays even though nothing joins it.",
                  "Tidying `4x + 9 + 2x` gives `6x + 9`, and the `9` stays even though nothing joins it.",
                  "Tidying `7y + 9 + 4y` gives `11y + 9`, and the `9` stays even though nothing joins it.")
    where = next((b for b in rd.all_brackets(c.above) if not b.after), None)
    if where and c.sc.ptype != "derivative":
        return (
            "One piece from the line above did not make it into your line.",
            f"Count what comes out of {q(where.term)} when you open it.",
            keep,
            f"Which part of {q(where.term)} has nothing to match it in {q(c.line)}?")
    return (
        "One part of the line above did not make it into your line.",
        f"Tick off the parts of {q(c.above)} one by one against your line.",
        keep,
        f"Which part of {q(c.above)} has no partner in {q(c.line)}?")


def exponent_rule_error(c: Ctx):
    site = c.d.site
    src = c.above
    if site == "power" or re.search(r"\)\s*\^", src) and re.search(r"\([^()]*\^[^()]*\)\s*\^", src):
        m = re.search(r"\(([^()]*\^[^()]*)\)\s*\^\s*\(?\d+\)?", src)
        piece = m.group(0) if m else c.focus()
        base = q(m.group(1)) if m else "the inside"
        return (
            "A power of a power means the inside is repeated several times.",
            f"Look at how you handled {q(piece)}.",
            c.pick("`(x^4)^2` is `x^4 * x^4`, which is `x^8`.", "`(x^5)^2` is `x^5 * x^5`, which is `x^10`."),
            f"In {q(piece)}, how many copies of {base} are multiplied together?")
    if "/" in src and site in ("div-ratio", "div-drop", "div-add"):
        piece = c.focus()
        return (
            "When you divide powers, each one below cancels one on top.",
            f"Look at the small raised numbers in {q(piece)}.",
            c.pick("`x^7/x^3` is `x^4`, because `3` of the `7` copies cancel.",
                   "`x^9/x^5` is `x^4`, because `5` of the `9` copies cancel."),
            f"In {q(piece)}, how many {q(c.var)} on top are left after cancelling with the ones below?")
    if site == "add":
        piece = c.focus()
        return (
            "Powers that are added cannot be squeezed into one power.",
            f"Look at what joins the powers in {q(piece)}.",
            c.pick("`x^4 * x^5` is `x^9`, but `x^4 + x^5` stays as it is.",
                   "`x^3 * x^6` is `x^9`, but `x^3 + x^6` stays as it is."),
            f"Are the powers in {q(piece)} multiplied or added, and what does your line assume?")
    piece = c.focus()
    return (
        "The small raised number says how many copies are multiplied, so count the copies.",
        f"Look at how you joined the powers in {q(piece)}.",
        c.pick("`x^4 * x^5` is `x^9`, because `4` copies and `5` copies sit side by side.",
               "`x^6 * x^7` is `x^13`, because `6` copies and `7` copies sit side by side.",
               "`y^3 * y^4` is `y^7`, because `3` copies and `4` copies sit side by side."),
        f"Write {q(piece)} out one copy at a time. How many copies do you count?")


def fraction_error(c: Ctx):
    piece = c.focus()
    if c.d.site == "add":
        fr = [t for side in rd.sides(c.above) for t in rd.terms(side) if "/" in t]
        two = fr[:2] if len(fr) >= 2 else [piece]
        unders = [u.split("/", 1)[1] for u in two if u.count("/") == 1]
        if len(unders) == 2 and unders[0] == unders[1]:
            under = bare(unders[0])
            return (
                "Fractions with the same bottom are added by adding only the tops.",
                f"Look at the bottoms of {shown(two)}.",
                c.pick("`3/7 + 2/7` is `(3 + 2)/7`, and the bottom stays `7`.",
                       "`4/9 + 3/9` is `(4 + 3)/9`, and the bottom stays `9`."),
                f"What happened to the bottom {q(under)} in your line, and what should happen to it?")
        return (
            "Fractions need the same bottom before you can add or take away.",
            f"Look at the bottoms of {shown(two)}.",
            c.pick("`1/4 + 1/5` becomes `5/20 + 4/20`, and then only the tops are added.",
                   "`1/5 + 1/7` becomes `7/35 + 5/35`, and then only the tops are added."),
            f"What bottom can {shown(two)} share, and what does each top turn into?")
    if c.d.site == "cancel":
        return (
            "You can only cross out something that multiplies the whole top and the whole bottom.",
            f"Look at what you crossed out in {q(piece)}.",
            c.pick("In `(5x)/(5y)` the `5` can go, but in `(x + 5)/5` it cannot.",
                   "In `(7x)/(7y)` the `7` can go, but in `(x + 7)/7` it cannot."),
            f"Does the thing you crossed out multiply every part of the top in {q(piece)}?")
    if c.d.site == "div-first":
        return (
            "The bottom of a fraction divides every part on top.",
            f"Look at which parts of the top you divided in {q(piece)}.",
            c.pick("`(15x + 20)/5` is `15x/5 + 20/5`.", "`(14x + 21)/7` is `14x/7 + 21/7`."),
            f"In {q(piece)}, which part on top was left without being divided?")
    return (
        "A rule for fractions was not followed here.",
        f"Look at the fractions in {q(c.above)}.",
        c.pick("`3/4 + 2/5` becomes `15/20 + 8/20` before anything is added.",
               "`3/5 + 2/7` becomes `21/35 + 10/35` before anything is added."),
        f"What did you do to the tops and bottoms in {q(piece)} to get your line?")


POWER_EXAMPLES = ("The derivative of `x^7` is `7x^6`: the `7` comes down and the power drops by one.",
                  "The derivative of `x^9` is `9x^8`: the `9` comes down and the power drops by one.",
                  "The derivative of `x^8` is `8x^7`: the `8` comes down and the power drops by one.")


def power_rule_error(c: Ctx):
    piece = c.focus().lstrip("-")
    negative = re.fullmatch(r"[\d\s]*/\s*\(?[a-z](\^\d+)?\)?", piece)
    ex = (c.pick("`1/x^5` is `x^(-5)`, and its derivative is `-5x^(-6)`.",
                 "`1/x^7` is `x^(-7)`, and its derivative is `-7x^(-8)`.") if negative else c.pick(*POWER_EXAMPLES))
    h3 = {
        "coef": f"What happened to the small raised number of {q(piece)} when you wrote your line?",
        "exp": f"Look at the small raised number in {q(piece)}. What should happen to it, and what happened in your line?",
        "raised": f"In your line, did the power from {q(piece)} go up or down?",
        "integrated": f"Did you take the derivative of {q(piece)}, or go the other way?",
    }.get(c.d.site, f"Take the derivative of just {q(piece)} on its own. Is that what your line has for it?")
    return (
        "For a power, the small raised number comes down in front and then drops by one.",
        f"Look at what you did with {q(piece)}.",
        ex, h3)


def _function_name(c: Ctx, piece: str) -> str:
    m = re.match(r"-?\s*[\d/ *]*\s*(a?r?c?sin|cos|tan|sec|csc|cot|ln|log|exp|sqrt|e)", piece)
    return m.group(1) if m else ""


def missing_chain_rule(c: Ctx):
    inside = bare(c.focus())
    whole = c.above
    if c.d.site == "pow":
        b = re.search(r"\(\s*" + re.escape(inside) + r"\s*\)\s*\^\s*\(?-?\d+\)?", c.above)
        whole = b.group(0) if b else f"({inside})"
        return (
            f"{q(inside)} sits inside the power, so its own derivative has to be multiplied in as well.",
            f"Look inside the bracket of {q(whole)}.",
            c.pick("The derivative of `(5x + 7)^3` is `3(5x + 7)^2` times `5`.",
                   "The derivative of `(7x + 4)^3` is `3(7x + 4)^2` times `7`."),
            f"What is the derivative of the inside, {q(inside)}, and where is it in your line?")
    pattern = r"(a?sin|a?cos|a?tan|sec|csc|cot|ln|sqrt)\s*\(\s*" + re.escape(inside) + r"\s*\)"
    m = re.search(pattern, c.above) or re.search(pattern, c.sc.problem)
    name = m.group(1) if m else (c.d.ctx.get("outer") or "")
    whole = m.group(0) if m else c.above
    wrap = q(name) if name and name != "the power" else "another function"
    return (
        f"{q(inside)} sits inside {wrap}, so its own derivative has to be multiplied in as well.",
        f"Look at what is inside {q(whole)}.",
        c.pick("The derivative of `sin(7x)` is `cos(7x)` times `7`.",
               "The derivative of `sin(9x)` is `cos(9x)` times `9`.",
               "The derivative of `sin(5x)` is `cos(5x)` times `5`."),
        f"What is the derivative of the inside, {q(inside)}, and where is it in your line?")


def _two_factors(c: Ctx, piece: str) -> Optional[Tuple[str, str]]:
    v = rd.value(piece, c.var, evaluate=False)
    if not isinstance(v, sp.Mul):
        return None
    m = re.match(r"^\s*(.+?)\s*\*?\s*((?:a?sin|a?cos|a?tan|sec|ln|log|exp|sqrt)\b.*|e\^.*)$", piece)
    if not m:
        return None
    a, b = m.group(1).strip().rstrip("*").strip(), m.group(2).strip()
    return (a, b) if rd.value(a, c.var) is not None and rd.value(b, c.var) is not None else None


def product_rule_error(c: Ctx):
    piece = c.focus()
    two = _two_factors(c, piece)
    f, g = (q(two[0]), q(two[1])) if two else ("the first piece", "the second piece")
    ex = c.pick("For `x^5 e^x` you get `5x^4 e^x + x^5 e^x`: each piece takes one turn to change.",
                "For `x^7 e^x` you get `7x^6 e^x + x^7 e^x`: each piece takes one turn to change.")
    expl = ((f"{f} and {g} are multiplied" if two else "Two pieces are multiplied") +
            ", so they take turns: change one, keep the other, and add the two results.")
    h3 = {
        "primes": f"Your line changes both pieces at once. While {f} changes, what should {g} look like?",
        "one": f"Your line shows one turn only. Which of {f} or {g} has not had its turn to change?",
        "minus": f"What sign joins the turn of {f} and the turn of {g} in your line?",
    }.get(c.d.site, f"Where in your line does {f} stay as it is while {g} changes?")
    return (expl, f"Look at the two pieces of {q(piece)}.", ex, h3)


def quotient_rule_error(c: Ctx):
    piece = c.focus()
    top, bottom = "", ""
    m = re.match(r"^\s*(.+?)\s*/\s*(.+?)\s*$", piece)
    if m and piece.count("/") == 1:
        top, bottom = bare(m.group(1)), bare(m.group(2))
    ex = c.pick("For `x^5/(x + 7)` you get `(5x^4 (x + 7) - x^5 * 1)/(x + 7)^2`.",
                "For `x^4/(x + 9)` you get `(4x^3 (x + 9) - x^4 * 1)/(x + 9)^2`.")
    squared = bool(re.search(r"\)\s*\^\s*2\s*$|[a-z]\s*\^\s*[24]\s*$", c.line))
    where = (f"Look at the order on the top of your line, next to {q(piece)}." if squared else
             f"Look at what is underneath in your line, next to {q(piece)}.")
    h3 = (f"With {q(top)} on top and {q(bottom)} underneath, does every place in your line match that pattern?"
          if top else f"Which part of your line {q(c.line)} does not sit where that pattern puts it?")
    return ("A fraction has its own derivative rule, and each part has one fixed place.", where, ex, h3)


TRIG_EXAMPLES = {
    "sin": ("The derivative of `sin(7x)` is `7cos(7x)`.", "The derivative of `sin(9x)` is `9cos(9x)`."),
    "cos": ("The derivative of `cos(7x)` is `-7sin(7x)`.", "The derivative of `cos(9x)` is `-9sin(9x)`."),
    "tan": ("The derivative of `tan(7x)` is `7sec(7x)^2`.", "The derivative of `tan(9x)` is `9sec(9x)^2`."),
}


def trig_derivative_error(c: Ctx):
    piece = c.focus()
    name = c.d.ctx.get("outer") or _function_name(c, piece)
    ex = c.pick(*TRIG_EXAMPLES.get(name, ("The derivative of `cos(7x)` is `-7sin(7x)`.",
                                          "The derivative of `cos(9x)` is `-9sin(9x)`.")))
    fn = q(name) if name else "this function"
    return (
        f"The derivative of {fn} was not written the way its rule says.",
        f"Look at what {q(piece)} turned into.",
        ex,
        f"What does {fn} turn into when you take its derivative, and does your line show that for {q(piece)}?")


def exp_log_error(c: Ctx):
    piece = c.focus()
    site = c.d.site
    if site == "chain":
        inside = bare(piece)
        where = "up in the power of `e`" if "e^" in c.above or "exp" in c.above else "inside `ln`"
        return (
            f"{q(inside)} sits {where}, so its own derivative has to be multiplied in as well.",
            f"Look at where {q(inside)} sits in {c.up}.",
            c.pick("The derivative of `e^(7x)` is `e^(7x)` times `7`.", "The derivative of `e^(9x)` is `e^(9x)` times `9`.")
            if "`e`" in where else
            c.pick("The derivative of `ln(7x + 4)` is `1/(7x + 4)` times `7`.",
                   "The derivative of `ln(9x + 5)` is `1/(9x + 5)` times `9`."),
            f"What is the derivative of the inside, {q(inside)}, and where is it in your line?")
    if site == "power":
        return (
            f"In {q(piece)} the {q(c.var)} is up in the power, so the rule for powers of {q(c.var)} does not fit.",
            f"Look at where {q(c.var)} sits in {q(piece)}.",
            c.pick("The derivative of `e^(7x)` is `7e^(7x)`, and the power stays as it was.",
                   "The derivative of `e^(9x)` is `9e^(9x)`, and the power stays as it was."),
            f"What did you do to the raised part of {q(piece)}, and should it change at all?")
    if site == "nolog":
        return (
            "A number other than `e` raised to a power brings an extra piece with it.",
            f"Look at the number at the bottom of {q(piece)}.",
            c.pick("The derivative of `5^x` is `5^x` times `ln(5)`.", "The derivative of `7^x` is `7^x` times `ln(7)`."),
            f"What extra piece should come with {q(piece)}, and is it in your line?")
    if "ln" in piece or "log" in piece:
        return (
            "The derivative of `ln` puts 1 over whatever is inside it.",
            f"Look at what you wrote for {q(piece)}.",
            c.pick("The derivative of `ln(x + 7)` is `1/(x + 7)`.", "The derivative of `ln(x + 9)` is `1/(x + 9)`."),
            f"What goes underneath the 1 when you take the derivative of {q(piece)}, and what did you write?")
    return (
        "The rule for `e` to a power was not followed here.",
        f"Look at what you wrote for {q(piece)}.",
        c.pick("The derivative of `e^(7x)` is `7e^(7x)`.", "The derivative of `e^(9x)` is `9e^(9x)`."),
        f"Take the derivative of just {q(piece)}. Which piece of the rule is different in your line?")


def integral_back(c: Ctx, expl: str, ex: str):
    """Every antiderivative slip can be found by going back: no need to say what is right."""
    target = q(c.above) if c.sc.from_problem else "the problem"
    return (expl, "Check your line by taking its derivative.", ex,
            f"Take the derivative of {q(c.line)}. Where is it different from {target}?")


def integration_error(c: Ctx):
    site = c.d.site
    piece = c.focus()
    if site == "is-integrand":
        return (
            "Your line is still the thing you were asked to work backwards from.",
            f"Compare your line with {q(piece)} in the problem.",
            c.pick("For `6x^5` the answer is `x^6 + C`, because the derivative of `x^6` is `6x^5`.",
                   "For `8x^7` the answer is `x^8 + C`, because the derivative of `x^8` is `8x^7`."),
            f"Which function has {q(piece)} as its derivative?")
    if site == "chain":
        ex = ("The derivative of `sin(7x)` is `7cos(7x)`, so going back from `cos(7x)` gives `sin(7x)/7`."
              if "cos" not in c.above else
              "The derivative of `e^(7x)` is `7e^(7x)`, so going back from `e^(7x)` gives `e^(7x)/7`.")
        return integral_back(c, "The inside brings out an extra number, and your line has to cancel it.", ex)
    if site == "const":
        return integral_back(c, "A plain number needs an `x` next to it when you go backwards.",
                             c.pick("Going back from `7` gives `7x`.", "Going back from `9` gives `9x`."))
    if site == "scale":
        return integral_back(c, "The number in front of your answer is off.",
                             c.pick("Going back from `12x^2` gives `4x^3`, because the derivative of `4x^3` is `12x^2`.",
                                    "Going back from `10x^4` gives `2x^5`, because the derivative of `2x^5` is `10x^4`."))
    if site == "usub":
        return integral_back(c, "One piece of the problem is the derivative of another piece, so it gets used up.",
                             c.pick("Going back from `7x^6 cos(x^7)` gives just `sin(x^7)`.",
                                    "Going back from `5x^4 cos(x^5)` gives just `sin(x^5)`."))
    if site == "swap":
        return integral_back(c, "`sin` and `cos` got mixed up on the way back.",
                             c.pick("The derivative of `sin(7x)` is `7cos(7x)`, and of `cos(7x)` is `-7sin(7x)`.",
                                    "The derivative of `sin(9x)` is `9cos(9x)`, and of `cos(9x)` is `-9sin(9x)`."))
    if site == "unintegrated":
        return (
            "One part was copied across without being worked backwards.",
            "Look for a part of your line that looks just like a part of the problem.",
            c.pick("Going back from `7` gives `7x`, so the `7` does not stay as it was.",
                   "Going back from `9` gives `9x`, so the `9` does not stay as it was."),
            f"You have {q(piece.lstrip('-'))} in your line. Which function has that as its derivative?")
    if "e^" in c.above or "exp" in c.above:
        ex = c.pick("The derivative of `e^(7x)` is `7e^(7x)`, so going back from `e^(7x)` gives `e^(7x)/7`.",
                    "The derivative of `e^(9x)` is `9e^(9x)`, so going back from `e^(9x)` gives `e^(9x)/9`.")
    elif "sin" in c.above or "cos" in c.above:
        ex = c.pick("The derivative of `sin(7x)` is `7cos(7x)`, and of `cos(7x)` is `-7sin(7x)`.",
                    "The derivative of `sin(9x)` is `9cos(9x)`, and of `cos(9x)` is `-9sin(9x)`.")
    else:
        ex = c.pick("Going back from `x^6` gives `x^7/7`: the power goes up by one and you divide by it.",
                                "Going back from `x^8` gives `x^9/9`: the power goes up by one and you divide by it.")
    return integral_back(c, "Going backwards, one part of your answer does not return to the problem.", ex)


def invalid_equation_step(c: Ctx):
    if c.line_is_list:
        return check_values(c, "Your value does not fit the equation above.", list_values(c), c.above)
    a, b = rd.sides(c.above), rd.sides(c.line)
    ex = c.pick("From `7x = 42`, dividing both sides by `7` gives `x = 6`.",
                "From `9x = 45`, dividing both sides by `9` gives `x = 5`.")
    expl = "An equation is like a balance, so both sides need the same move."
    where = f"Compare each side of your line with {q(c.above)}."
    if len(a) == 2 and len(b) == 2:
        same = [rd.value(a[i], c.var) is not None and rd.value(a[i], c.var) == rd.value(b[i], c.var) for i in (0, 1)]
        if same[0] != same[1]:
            kept = 0 if same[0] else 1
            moved = a[1 - kept]
            return (expl, where, ex,
                    f"You changed {q(moved)} into {q(b[1 - kept])}. What did that same move do to {q(a[kept])}?")
    return (expl, where, ex,
            f"Which move takes you from {q(c.above)} to {q(c.line)}, and did both sides get all of it?")


def lost_solution(c: Ctx):
    if c.line_is_list:
        values = list_values(c)
        n = "one value" if len(values) == 1 else f"{len(values)} values"
        root = "^2" in c.above and "(" not in c.above
        ex = (c.pick("`x^2 = 49` is true for `7` and also for `-7`.", "`x^2 = 64` is true for `8` and also for `-8`.")
              if root and not re.search(r"\^2\s*[-+]\s*\d*x|=\s*\d*x\b", c.above) else
              c.pick("`(x - 7)(x + 5) = 0` has two answers, one from each bracket.",
                     "`(x - 9)(x + 4) = 0` has two answers, one from each bracket."))
        return (
            "An equation can be true for more than one value, and your list is short.",
            f"Look at {q(c.above)} again and ask how many values can make it true.",
            ex,
            f"You wrote {n}. What other value of {q(c.var)} makes {q(c.above)} true?")
    return (
        f"Dividing by {q(c.var)} or taking a root can throw an answer away.",
        f"Look at what disappeared between {q(c.above)} and your line.",
        c.pick("`x^2 = 7x` can be written `x(x - 7) = 0`, and that keeps both answers.",
               "`x^2 = 9x` can be written `x(x - 9) = 0`, and that keeps both answers."),
        f"Which value of {q(c.var)} makes {q(c.above)} true but not {q(c.line)}?")


def extraneous_solution(c: Ctx):
    values = list_values(c)
    eq = c.sc.equation or c.above
    return (
        "Some steps can create a value that does not work in the first equation.",
        f"Test your values in the equation you started with, {q(eq)}.",
        c.pick("`x = 7` squared gives `x^2 = 49`, which also lets `-7` in.",
               "`x = 9` squared gives `x^2 = 81`, which also lets `-9` in."),
        f"Put {shown(values[:3])} into {q(eq)} one at a time. Does each one make it true?")


def unsure(c: Ctx):
    """Nothing to blame with any confidence: say only what is certain."""
    piece = c.focus() if c.d.type != "unknown" else ""
    expl = f"This line does not follow from {c.up}, and I cannot tell which step slipped."
    where = (f"Compare your line with {q(c.above)} one part at a time." if not c.sc.from_problem else
             f"Compare your line with the problem, {q(c.above)}, one part at a time.")
    ex = c.pick("Make one small move per line: from `5(x + 7)`, first write `5x + 35`.",
                "Make one small move per line: from `3(x + 9)`, first write `3x + 27`.")
    if c.sc.ptype in ("expand", "factor", "simplify"):
        h3 = f"Put {q(c.var + ' = 2')} into {q(c.above)} and into {q(c.line)}. Do you get the same number?"
    elif c.sc.ptype == "integral":
        h3 = f"Take the derivative of {q(c.line)}. Where is it different from the problem?"
    elif c.line_is_list:
        return check_values(c, expl, list_values(c), c.sc.equation or c.above)
    else:
        h3 = f"Which rule takes you from {q(c.above)} to {q(c.line)}?"
    if piece and piece not in (c.above, c.line) and c.sc.ptype == "derivative":
        h3 = f"Work out the part that comes from {q(piece)} again. Do you get what your line has?"
    return (expl, where, ex, h3)


BUILDERS = {
    "sign_error": sign_error,
    "arithmetic_slip": arithmetic_slip,
    "distribution_error": distribution_error,
    "exponent_rule_error": exponent_rule_error,
    "fraction_error": fraction_error,
    "dropped_term": dropped_term,
    "power_rule_error": power_rule_error,
    "missing_chain_rule": missing_chain_rule,
    "product_rule_error": product_rule_error,
    "quotient_rule_error": quotient_rule_error,
    "trig_derivative_error": trig_derivative_error,
    "exp_log_error": exp_log_error,
    "integration_error": integration_error,
    "invalid_equation_step": invalid_equation_step,
    "lost_solution": lost_solution,
    "extraneous_solution": extraneous_solution,
    "unknown": unsure,
}

GENERIC_EXPLANATION = "This line does not follow from the one above."
GENERIC = (
    "Compare this line with the one above, one part at a time.",
    "Make one small move per line, so each one is easy to check.",
    "Which part of your line are you least sure about, and how did you get it?",
)


# ---------------------------------------------------------------- never give it away


def spans(text: str) -> List[str]:
    return re.findall(r"`([^`]+)`", text)


def _written_terms(s: str) -> set:
    out = set()
    for side in rd.sides(s):
        for t in rd.terms(side):
            out.add(re.sub(r"[\s*]+", "", t))
    return out


def corrections(problem: dict, sc: Scene) -> Tuple[set, list]:
    """Values the student should arrive at and has not written: they must not be quoted.

    Returns (terms as SymPy values, solution values)."""
    var = sc.var
    x = sp.Symbol(var)
    terms: set = set()
    values: list = []
    have = rd.parts(rd.side_value(sc.line, var)) if sc.ptype != "solve" else {}
    try:
        if sc.ptype == "solve":
            from .problem import load_problem
            sset = load_problem(problem).solset()
            values = list(sset.values) if sset.kind == "finite" else []
        elif sc.ptype == "derivative":
            v = rd.value(sc.above, var)
            if v is not None:
                right = nm.safe_doit(v) if v.has(sp.Derivative) else nm.safe_diff(v, x)
                if sc.from_problem or v.has(sp.Derivative):
                    terms = {c * m for m, c in rd.parts(right).items() if have.get(m) != c}
                else:
                    terms = {c * m for m, c in rd.parts(v).items() if have.get(m) != c}
        elif sc.ptype != "integral":
            v = rd.value(sc.above, var)
            terms = {c * m for m, c in rd.parts(v).items() if have.get(m) != c}
    except Exception:
        pass
    return terms, values


def _answer_inside(sc: Scene, missing: set) -> bool:
    """The wrong line is the answer with something extra, or with its overall sign flipped,
    so repeating it would read as the answer."""
    v = rd.value(sc.line, sc.var)
    target = rd.value(sc.above, sc.var)
    if v is None or target is None:
        return False
    if sc.ptype == "derivative":
        have = rd.parts(v)
        right = rd.parts(nm.safe_doit(target) if target.has(sp.Derivative) else
                         nm.safe_diff(target, sp.Symbol(sc.var)) if sc.from_problem else target)
        return bool(right) and len(have) > len(right) and all(have.get(m) == c for m, c in right.items())
    if sc.ptype == "integral":
        return nm.safe_diff(-v, sp.Symbol(sc.var)) == target
    return False


def gives_away(problem: dict, sc: Scene, text: str, forbidden: Tuple[set, list], own_work_ok: bool = True) -> bool:
    """Would this text hand the student the fix? A text that cannot be checked counts as yes."""
    try:
        return spoiler_check(problem, text)["spoiler"] or _quotes_the_fix(sc, text, forbidden, own_work_ok)
    except Exception:
        return True


def _quotes_the_fix(sc: Scene, text: str, forbidden: Tuple[set, list], own_work_ok: bool) -> bool:
    terms, values = forbidden
    mine = _written_terms(sc.line)
    for span in spans(text):
        squash = re.sub(r"[\s*]+", "", span)
        if squash == re.sub(r"[\s*]+", "", sc.line) and _answer_inside(sc, terms):
            return True
        if squash in mine or squash == re.sub(r"[\s*]+", "", sc.line):
            continue
        if own_work_ok and squash in re.sub(r"[\s*]+", "", sc.above):
            continue          # quoting the line above is pointing, not telling
        if sc.ptype == "solve":
            m = re.fullmatch(re.escape(sc.var) + r"=(.+)", squash)
            if m and squash not in re.sub(r"[\s*]+", "", sc.above + sc.equation):
                v = rd.value(m.group(1), sc.var)
                if v is not None and any(v == w for w in values):
                    return True
            continue
        v = rd.value(span, sc.var)
        if v is None or v == sp.Symbol(sc.var) or v.is_Number and squash in rd.numbers(sc.above, sc.line):
            continue
        if any(v == t for t in terms):
            return True
        # a tiny example must not happen to contain the term the student still has to find
        for piece in re.split(r"[=*]|(?<=[\w)])\s*[+]", span):
            w = rd.value(piece, sc.var)
            if w is not None and w.free_symbols and w != sp.Symbol(sc.var) and \
                    not (own_work_ok and re.sub(r"[\s*]+", "", piece) in re.sub(r"[\s*]+", "", sc.above + sc.line)) and \
                    any(w == t for t in terms):
                return True
        if sc.ptype == "integral" and v.free_symbols and not v.has(sp.Derivative):
            d = nm.safe_diff(v, sp.Symbol(sc.var))
            target = rd.value(sc.above, sc.var)
            if target is not None and d == target:
                return True
    return False


def _capital(t: str) -> str:
    return t[:1].upper() + t[1:]


def compose(problem: dict, d: Diag, sc: Scene) -> Words:
    """All texts for one diagnosis. Anything that would give the fix away is swapped for a neutral line."""
    sure = d.confidence >= LOW_CONFIDENCE and d.type != "unknown"
    try:
        c = Ctx(d, sc)
        sure = sure and not (d.type == "dropped_term" and nothing_missing(c))
        if sure:
            expl, h1, h2, h3 = BUILDERS.get(d.type, unsure)(c)
        else:
            expl, h1, h2, h3 = unsure(c)
        forbidden = corrections(problem, sc)
    except Exception:
        expl, (h1, h2, h3), forbidden = GENERIC_EXPLANATION, GENERIC, (set(), [])
    # a term that went missing is itself the fix, so it may not be quoted even from their own line
    own = d.type != "dropped_term"
    texts = []
    for choice, fallback in zip((expl, h1, h2, h3), (GENERIC_EXPLANATION,) + GENERIC):
        variants = choice if isinstance(choice, tuple) else (choice,)
        variants += tuple(t.replace(q(sc.var), sc.var) for t in variants)  # a lone `x` can look like the answer x
        # a whole line that already equals the answer is named instead of repeated
        above = "the problem" if sc.from_problem else "the line above"
        variants += tuple(t.replace(q(sc.above), above).replace(q(sc.line), "your line") for t in variants)
        texts.append(next((_capital(t) for t in variants if not gives_away(problem, sc, t, forbidden, own)), fallback))
    label = LABELS.get(d.type, UNSURE_LABEL) if sure else UNSURE_LABEL
    return Words(label, texts[0], texts[1:])


def clamp_level(level) -> int:
    try:
        return max(1, min(3, int(level)))
    except Exception:
        return 1


def generic_hint(level: int) -> str:
    return GENERIC[clamp_level(level) - 1]


# ---------------------------------------------------------------- unfinished and unreadable work
INCOMPLETE = {
    "unevaluated": (
        "Your lines are correct so far, but the derivative is not finished yet.",
        "Your last line still contains an unevaluated d/dx. Which part can you still work out?",
        "Work out {focus}. What do you get?"),
    "unevaluated_integral": (
        "Your lines are correct so far, but there is still an integral left to work out.",
        "Your last line still contains an integral sign. Which antiderivative do you know for what is inside it?",
        "Work out {focus}. What do you get?"),
    "restated": (
        "You have restated the problem. Now take the first real step.",
        "Which differentiation rule fits the shape of the expression?",
        "Start with the outermost operation of the expression. What rule does it call for?"),
    "not_expanded": (
        "Correct so far, but the answer is not fully expanded yet.",
        "Is there still a product of brackets or a power of a sum in your last line? Have you combined like terms?",
        "Multiply out {focus}, then collect like terms."),
    "not_factored": (
        "Correct so far, but the answer is not fully factored yet.",
        "Can any bracket or term in your last line still be factored? Is there a common factor?",
        "Try factoring {focus} further."),
    "not_simplified": (
        "Correct so far, but this can be simplified further.",
        "Look for like terms to combine, common factors to cancel, or identities to use.",
        "Which part of {focus} can still be simplified?"),
    "not_isolated": (
        "Correct so far, but x is not alone yet.",
        "Keep going until your last line has the form x = a number (or several numbers).",
        "Which operation gets x alone in {focus}?"),
    "roots_unsimplified": (
        "Your roots are right, but they are not in simplest form yet.",
        "Look for a radical that contains a perfect square, or a fraction whose top and bottom share a factor.",
        "Can the radical or the fraction in your last line be simplified further?"),
    "empty": (
        "Write your first step on the first line.",
        "Each line should be one small step that keeps the value the same.",
        "Start by restating the problem or by applying the first rule you need.",
    ),
}

FORMAT_EXAMPLES = "`2x^2 + 3x`, `sin(3x)`, `d/dx(x^2)`, or for equations `x = 2 or x = -3`"

UNPARSEABLE = (
    "I could not read this line as math. Check the brackets and the operators.",
    "Write plain text math: powers with ^, products like 2x or 2*x, functions with brackets. Examples: " + FORMAT_EXAMPLES + ".",
    "Details: {err}. Examples of accepted input: " + FORMAT_EXAMPLES + ".",
)


def _fill(tpl: str, **kw) -> str:
    for k, v in kw.items():
        tpl = tpl.replace("{" + k + "}", str(v))
    return tpl


def incomplete_hint(reason: str, level: int, focus: str = "") -> str:
    tpl = INCOMPLETE.get(reason, INCOMPLETE["not_simplified"])
    return _fill(tpl[clamp_level(level) - 1], focus=focus or "your last line")


def unparseable_hint(level: int, err: str = "") -> str:
    return _fill(UNPARSEABLE[clamp_level(level) - 1], err=err or "the line could not be read")
