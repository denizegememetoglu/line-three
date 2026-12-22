"""Spoiler guard: does a piece of free text state the final answer?

The guard pulls candidate expressions out of free text (a hint, an LLM reply)
and tests each one against the problem's final answer with the same numeric
and symbolic checks the step checker uses. Candidates come from three places:

- explicit math: `backticks`, $...$, $$...$$, \\(...\\) and \\[...\\];
- runs of math-looking tokens in the prose;
- the words right after an answer cue ("the answer is 5", "the solutions
  are 2 and 3", "you should get 4x + 4").

LaTeX (\\frac, \\sqrt, \\left( ... \\right), \\text{ or }, ^{2}) and Unicode
math (x², ·, −, √) are converted to the ASCII notation the parser reads before
anything is extracted.

Low-information candidates, a bare number or the bare variable, only count
when they are explicit or follow an answer cue, so "look at line 2" is never a
spoiler even when the answer is x = 2. Solution values written without
"x =" count when they are explicit (two or more values) or cued (any number).
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

import sympy as sp

from . import numeric as nm
from .equations import compare_sets, parse_solve_line
from .forms import is_expanded, is_factored, is_simplified
from .parse import ParseError, normalize, parse_math
from .problem import Prob, load_problem

_FUNCS = {"sin", "cos", "tan", "sec", "csc", "cot", "asin", "acos", "atan", "arcsin", "arccos", "arctan",
          "sinh", "cosh", "tanh", "exp", "ln", "log", "log10", "sqrt", "abs"}
_TOKEN_OK = re.compile(r"^[0-9A-Za-z.^*/+\-=()±,|]+$")
_PUNCT = ".,;:!?\"'"
MAX_RUN = 40      # tokens kept from one run of math-looking words
BUDGET = 200      # candidate expressions checked per text

# ---------------------------------------------------------------- normalisation

_SUPERS = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺"
_SUP_MAP = str.maketrans(_SUPERS, "0123456789-+")
_UNICODE = {
    "·": "*", "⋅": "*", "∙": "*", "×": "*", "∗": "*",
    "−": "-", "–": "-", "‐": "-", "‑": "-", "—": " ; ",
    "÷": "/", "∕": "/", "π": "pi", "∓": "±", "＝": "=", "∈": " in ",
    "≈": " ; ", "→": " ; ", "⇒": " ; ", "⟹": " ; ", "⟶": " ; ", "↦": " ; ", "∴": " ; ", "•": " ; ",
    "\u00a0": " ", "\u2009": " ", "\u202f": " ", "\u2002": " ", "\u2003": " ",
}


def _unicode_ascii(text: str) -> str:
    """x² -> x^2, x⁻¹ -> x^(-1), √(x) -> sqrt(x), · -> *, − -> -, π -> pi."""
    def sup(m: re.Match) -> str:
        s = m.group(0).translate(_SUP_MAP)
        return "^" + (s if len(s) == 1 else f"({s})")

    text = re.sub(f"[{_SUPERS}]+", sup, text)
    text = re.sub(r"√\s*\(", "sqrt(", text)
    text = re.sub(r"√\s*([0-9]+(?:\.[0-9]+)?|[A-Za-z])", r"sqrt(\1)", text)
    for a, b in _UNICODE.items():
        text = text.replace(a, b)
    return text


def _markup(text: str) -> str:
    """Markdown that chat models add: **bold**, __bold__, bullets, numbered steps, code fences."""
    text = re.sub(r"```[a-zA-Z]*", " ; ", text)
    text = re.sub(r"(?<![\w)])\*\*(?=\S)(.+?)(?<=\S)\*\*(?![\w(])", r" \1 ", text, flags=re.S)
    text = re.sub(r"__(.+?)__", r" \1 ", text, flags=re.S)
    text = re.sub(r"(?m)^\s*(?:[-*+]|\d+[.)])\s+", " ; ", text)
    text = re.sub(r"(?m)^\s*#+\s*", " ; ", text)
    return text


def _brace_group(s: str, i: int) -> Optional[Tuple[str, int]]:
    """s[i] must be '{'. Returns (content, index after the matching '}')."""
    if i >= len(s) or s[i] != "{":
        return None
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    return None


def _frac_to_slash(s: str) -> str:
    """\\frac{a}{b} -> ((a)/(b)), nested braces and \\dfrac / \\tfrac included."""
    for _ in range(40):
        m = re.search(r"\\[dt]?frac\s*", s)
        if not m:
            return s
        a = _brace_group(s, m.end())
        if a is None:
            short = re.match(r"\\[dt]?frac\s*(\d)(\d)", s[m.start():])
            if not short:
                return s
            s = s[:m.start()] + f"(({short.group(1)})/({short.group(2)}))" + s[m.start() + short.end():]
            continue
        j = a[1]
        while j < len(s) and s[j].isspace():
            j += 1
        b = _brace_group(s, j)
        if b is None:
            return s
        s = s[:m.start()] + "((" + a[0] + ")/(" + b[0] + "))" + s[b[1]:]
    return s


_LATEX_FN = r"arcsin|arccos|arctan|sinh|cosh|tanh|sin|cos|tan|sec|csc|cot|ln|log|exp|sqrt"


def _strip_latex(s: str) -> str:
    """Turn the LaTeX a chat model writes into the ASCII notation the parser reads."""
    s = re.sub(r"\\(?:begin|end)\s*\{[^{}]*\}", " ; ", s)
    s = s.replace("\\\\", " ; ").replace("&", " ")
    s = re.sub(r"\\(?:,|;|:|!|\s|quad\b|qquad\b|displaystyle\b|textstyle\b)", " ", s)
    s = re.sub(r"\\(?:text|mathrm|operatorname|mathit|textrm|mbox)\s*\{([^{}]*)\}", r" \1 ", s)
    s = _frac_to_slash(s)
    s = s.replace("\\left", "").replace("\\right", "")
    s = re.sub(r"\\(?:cdot|times|ast)(?![A-Za-z])", "*", s)
    s = re.sub(r"\\(?:pm|mp)(?![A-Za-z])", "±", s)
    s = re.sub(r"\\pi(?![A-Za-z])", "pi", s)
    s = re.sub(r"\\in(?![A-Za-z])", " in ", s)
    s = re.sub(r"\\[{}]", lambda m: " " + m.group(0)[1] + " ", s)
    s = re.sub(rf"\\({_LATEX_FN})(?![A-Za-z])", r" \1", s)
    s = re.sub(r"\\[A-Za-z]+", " ; ", s)          # any other command separates statements
    s = re.sub(r"\^\{\s*(\d+)\s*\}", r"^\1", s)
    for _ in range(6):
        t = re.sub(r"\^\{([^{}]*)\}", r"^(\1)", s)
        if t == s:
            break
        s = t
    s = s.replace("{", "(").replace("}", ")")
    s = s.replace("\\", " ")
    return s


_DELIMS = re.compile(r"\\[()\[\]]|\$+|`")


_BOLD = re.compile(r"(?<![\w)])\*\*(?=\S)(.+?)(?<=\S)\*\*(?![\w(])|(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)", re.S)


def _bold_math(text: str, var: str) -> List[str]:
    """**x + 3** in a chat reply is an emphasised result: treat pure-math bold text as explicit."""
    out = []
    for m in _BOLD.finditer(text):
        c = (m.group(1) or m.group(2) or "").strip()
        toks = c.split()
        if toks and all(_is_mathy(t.strip(".,;:!?"), var) or t.lower() in ("or", "and") for t in toks):
            out.append(c)
    return out


def _explicit_math(text: str) -> List[str]:
    out = re.findall(r"`([^`]+)`", text)
    out += re.findall(r"\$\$(.+?)\$\$", text, flags=re.S)
    out += re.findall(r"(?<!\$)\$([^$]+)\$(?!\$)", re.sub(r"\$\$(.+?)\$\$", " ", text, flags=re.S))
    out += re.findall(r"\\\((.+?)\\\)", text, flags=re.S)
    out += re.findall(r"\\\[(.+?)\\\]", text, flags=re.S)
    return [o.strip() for o in out if o.strip()]


# ---------------------------------------------------------------- candidate extraction


def _is_mathy(tok: str, var: str) -> bool:
    if not tok or not _TOKEN_OK.match(tok):
        return False
    core = tok.strip("()+-*/^=,.|")
    named = core in (var, "e", "pi", "C") or core.lower() in _FUNCS
    if re.fullmatch(r"[A-Za-z]+", core) and not named:
        return False          # a word such as "(and" or "that)", not math
    if re.search(r"\d", tok) or re.search(r"[\^*/=±()|]", tok) and core != "":
        return True
    if named:
        return True
    if re.fullmatch(r"[+\-=*/^±]+", tok):
        return True
    return False


def _clean_tok(tok: str) -> Tuple[str, bool]:
    """Strip sentence punctuation. Returns (token, ends_run)."""
    t = tok.rstrip(".;:!?\"'")
    t = t.lstrip("\"'")
    return t, bool(t) and tok != t and bool(tok[len(t):])


def _lead_run(tokens: List[str], var: str) -> List[str]:
    """The run of math-looking tokens that starts at tokens[0] (empty if none)."""
    cur: List[str] = []
    for ti, tok in enumerate(tokens):
        if tok.lower() in ("or", "and") and cur and ti + 1 < len(tokens) and \
                _is_mathy(tokens[ti + 1].rstrip(".;:!?\"',"), var):
            cur.append(tok.lower())
            continue
        t, ends = _clean_tok(tok)
        if not _is_mathy(t.rstrip(","), var):
            break
        cur.append(t)
        if ends:
            break
    return cur


def _boundary(tokens: List[str], k: int) -> bool:
    """Is there a statement boundary between tokens[k-1] and tokens[k]?"""
    a, b = tokens[k - 1], tokens[k]
    return a.endswith((",", "=")) or b.startswith("=") or a in ("or", "and") or b in ("or", "and")


def _runs(text: str, var: str) -> List[List[str]]:
    """Runs of math-looking words. Each run is a list of candidate strings, longest first."""
    tokens = text.split()
    runs: List[List[str]] = []
    cur: List[str] = []
    for ti, tok in enumerate(tokens):
        if tok.lower() in ("or", "and") and cur and ti + 1 < len(tokens) and \
                _is_mathy(tokens[ti + 1].rstrip(".;:!?\"',"), var):
            cur.append(tok.lower())
            continue
        t, ends = _clean_tok(tok)
        if _is_mathy(t.rstrip(","), var):
            cur.append(t)
            if ends:
                runs.append(cur)
                cur = []
        else:
            if cur:
                runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    out: List[List[str]] = []
    for r in runs:
        while r and r[-1] in ("+", "-", "*", "/", "^", "=", "±", "or", "and"):
            r = r[:-1]          # "5x +" before a word: the operator dangles
        while r and r[0] in ("+", "*", "/", "^", "or", "and"):
            r = r[1:]
        if not r:
            continue
        pieces = [r[:MAX_RUN]] if len(r) <= MAX_RUN else [r[:MAX_RUN], r[-MAX_RUN:]]
        for rr in pieces:
            n = len(rr)
            spans = {(0, n)}
            for k in range(1, n):
                if _boundary(rr, k):
                    spans.add((k, n))
                    spans.add((0, k))
            cands = []
            for (a, b) in sorted(spans, key=lambda ab: (-(ab[1] - ab[0]), ab[0])):
                s = " ".join(rr[a:b]).strip().rstrip(",")
                if s and s not in ("or", "and"):
                    cands.append(s)
            if cands:
                out.append(cands)
    return out


_CUE = re.compile(
    r"\b(?:answers?|results?|solutions?|roots?|zeros?|final\s+(?:line|step|form|expression|answer)|"
    r"get|gets|got|end(?:s)?\s+up\s+with|arrive\s+at|obtain|comes?\s+out\s+(?:as|to)|"
    r"simplif(?:y|ies)\s+to|reduces?\s+to|works?\s+out\s+(?:as|to)|equals?|is\s+equal\s+to|"
    r"should\s+read|gives?|becomes?)\b", re.I)
_LINK = {"is", "are", "was", "were", "be", "should", "would", "will", "must", "then", "just", "simply",
         "exactly", "equal", "to", "as", "of", "so", ":", "=", "set", "in", "the"}


_NUM_WORDS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}
_NUM_WORDS.update({"thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70",
                   "eighty": "80", "ninety": "90", "half": "1/2"})
_NOUN_CUE = ("answer", "result", "solution", "root", "zero", "value")


def _words_to_digits(tokens: List[str]) -> List[str]:
    """'negative five' -> '-5', 'one half' -> '1/2'. Used only right after an answer cue."""
    out: List[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        core = t.lower().strip(".,;:!?\"'")
        tail = t[len(t.rstrip(".,;:!?\"'")):]
        if core in ("negative", "minus") and i + 1 < len(tokens) and \
                tokens[i + 1].lower().strip(".,;:!?\"'") in _NUM_WORDS:
            nxt = tokens[i + 1]
            out.append("-" + _NUM_WORDS[nxt.lower().strip(".,;:!?\"'")] + nxt[len(nxt.rstrip(".,;:!?\"'")):])
            i += 2
            continue
        if core in ("one", "a") and i + 1 < len(tokens) and tokens[i + 1].lower().strip(".,;:!?\"'") == "half":
            nxt = tokens[i + 1]
            out.append("1/2" + nxt[len(nxt.rstrip(".,;:!?\"'")):])
            i += 2
            continue
        out.append(_NUM_WORDS[core] + tail if core in _NUM_WORDS else t)
        i += 1
    return out


def _cued(text: str, var: str) -> List[List[str]]:
    """For each answer cue, the math that directly follows it: prefixes, longest first."""
    out: List[List[str]] = []
    var_cue = re.compile(rf"(?<![A-Za-z]){re.escape(var)}\s+(?:is|equals|must\s+be|should\s+be|would\s+be|in)\b", re.I)
    matches = sorted(list(_CUE.finditer(text)) + list(var_cue.finditer(text)), key=lambda m: m.start())
    for m in matches:
        toks = text[m.end():m.end() + 240].split()
        i = 0
        while i < len(toks) and toks[i].lower().strip(":,") in _LINK | {""}:
            i += 1
        rest = toks[i:]
        # Spelled-out numbers only count right after "x is", "x equals" or "the answer is":
        # "you get two solutions" must never read as "you get 2".
        if m.group(0).lower().startswith(_NOUN_CUE) or m.re is not _CUE:
            rest = _words_to_digits(rest[:8]) + rest[8:]
        run = _lead_run(rest, var)
        cands = []
        for k in range(len(run), 0, -1):
            if k < len(run) and not _boundary(run, k):
                continue
            s = " ".join(run[:k]).strip().rstrip(",")
            if s and s not in ("or", "and"):
                cands.append(s)
        if cands:
            out.append(cands)
    return out


# ---------------------------------------------------------------- matching


def _parse_piece(s: str, var: str) -> Optional[sp.Basic]:
    try:
        return parse_math(s, var)
    except ParseError:
        return None


def _is_answer_expr(pr: Prob, piece: sp.Basic, raw: sp.Basic) -> bool:
    x = pr.x
    if piece.has(sp.Derivative) or piece.has(sp.Integral):
        return False
    if pr.type == "derivative":
        return nm.equal(piece, pr.target, pr.var) is True
    if pr.type == "integral":
        if not piece.has(x):
            return False
        p0 = piece.subs(sp.Symbol("C"), 0)
        if nm.equal(p0, pr.expr_ev, pr.var) is True:
            return False
        d = nm.safe_diff(p0, x)
        return nm.equal(d, pr.expr_ev, pr.var) is True
    if pr.type in ("simplify", "expand", "factor"):
        # Restating the problem is not a spoiler. Compare the unevaluated form:
        # SymPy evaluates 2x + 3x - x + 4 to 4x + 4 on its own, and the
        # evaluated forms of problem and answer can be identical.
        if raw == pr.expr_raw:
            return False
        if nm.equal(piece, pr.expr_ev, pr.var) is not True:
            return False
        if pr.type == "expand":
            return is_expanded(raw, piece)
        if pr.type == "factor":
            return is_factored(raw, pr.expr_ev)
        return is_simplified(raw, piece, pr.expr_ev, pr.expr_raw)
    return False


def _value_list(s: str, var: str) -> Optional[list]:
    s = s.strip()
    if len(s) > 1 and s[0] in "({[" and s[-1] in ")}]":
        s = s[1:-1]
    parts = [p for p in re.split(r"\s*,\s*|\s+(?:or|and)\s+", s) if p.strip()]
    if not parts:
        return None
    vals = []
    try:
        for p in parts:
            if "±" in p:
                a, _, b = p.partition("±")
                b = b.strip()
                if a.strip():
                    vals += [parse_math(f"{a} + ({b})", var), parse_math(f"{a} - ({b})", var)]
                else:
                    vals += [parse_math(b, var), parse_math(f"-({b})", var)]
            else:
                vals.append(parse_math(p, var))
    except ParseError:
        return None
    if any(v.free_symbols for v in vals):
        return None
    return vals


def _is_answer_solution(pr: Prob, s: str, kind: str) -> Tuple[bool, Optional[str], list]:
    """Returns (hit, how parse_solve_line read the text, solution values the text states)."""
    sset = pr.solset()
    if sset.kind != "finite":
        return False, None, []
    try:
        line = parse_solve_line(s, pr.var)
    except ParseError:
        line = None
    if line is None and re.search(r"\band\b", s):
        try:
            line = parse_solve_line(re.sub(r"\band\b", "or", s), pr.var)
        except ParseError:
            line = None
    if line is not None and line.kind == "list":
        if not sset.values:
            return False, line.kind, []
        lost, gained = compare_sets(sset.values, line.values, line.decimal)
        return (not lost and not gained), line.kind, list(line.values)
    if line is not None and line.kind == "empty":
        return (not sset.values), line.kind, []
    if line is not None and line.kind == "union" and sset.values:
        lost, gained = compare_sets(sset.values, line.values)
        return (not lost and not gained), line.kind, []
    if line is None and "=" not in s and kind in ("explicit", "cued") and sset.values:
        vals = _value_list(s, pr.var)
        need = 1 if kind == "cued" else 2
        if vals and len(vals) >= need:
            lost, gained = compare_sets(sset.values, vals)
            return (not lost and not gained), None, (vals if kind == "cued" else [])
    return False, (line.kind if line is not None else None), []


def _stated_union_is_answer(pr: Prob, vals: list) -> bool:
    sset = pr.solset()
    if sset.kind != "finite" or len(sset.values) < 2 or not vals:
        return False
    lost, gained = compare_sets(sset.values, vals)
    return not lost and not gained


def spoiler_check(problem: dict, text: str) -> dict:
    try:
        pr = load_problem(problem)
    except Exception:
        return {"spoiler": False, "matches": []}
    uni = _unicode_ascii(text or "")
    text = _markup(uni)
    groups: List[Tuple[str, List[str]]] = []
    for e in _explicit_math(text) + _bold_math(uni, pr.var):
        e = _strip_latex(e)
        groups.append(("explicit", [e]))
        for cands in _cued(e, pr.var):
            groups.append(("cued", cands))
        for part in e.split(";"):
            if part.strip() and part.strip() != e:
                groups.append(("explicit", [part.strip()]))
        for run in _runs(e, pr.var):
            groups.append(("explicit", run))
    prose = _strip_latex(_DELIMS.sub(" ", text))
    prose = re.sub(r"(?<![<>!=])=(?!=)", " = ", prose)
    for cands in _cued(prose, pr.var):
        groups.append(("cued", cands))
    for run in _runs(prose, pr.var):
        groups.append(("run", run))

    complete = ("list", "empty")
    stated: list = []         # (text, values) for solution statements that were not the whole answer
    matches: List[str] = []
    seen = set()          # (candidate, kind) already checked
    line_kind = {}        # candidate -> how parse_solve_line read it
    budget = BUDGET
    for kind, cands in groups:
        for ci, s in enumerate(cands):
            key = s.replace(" ", "")
            if (key, kind) in seen:
                # A complete solution list ("x = 2 or x = -1") is one statement:
                # its parts are not separate claims about the answer.
                if ci == 0 and line_kind.get(key) in complete:
                    break
                continue
            if budget <= 0:
                break
            seen.add((key, kind))
            budget -= 1
            hit, lk = False, None
            try:
                if pr.type == "solve":
                    hit, lk, vals = _is_answer_solution(pr, s, kind)
                    if not hit and vals:
                        stated.append((s, vals))
                else:
                    pieces = [normalize(s)]
                    if "=" in s:
                        pieces = [t.strip() for t in s.split("=") if t.strip()]
                    parsed = [(part, _parse_piece(part, pr.var)) for part in pieces]
                    for pi, (part, piece) in enumerate(parsed):
                        if piece is None:
                            continue
                        low_info = bool(getattr(piece, "is_Symbol", False) or getattr(piece, "is_Number", False))
                        # "x^2 * x^3 / x^4 = x" claims a value for an expression in x,
                        # so even a bare x or a bare number on one side counts.
                        claim = len(parsed) == 2 and parsed[1 - pi][1] is not None and parsed[1 - pi][1].has(pr.x)
                        if kind == "run" and not claim and (low_info or not piece.has(pr.x)):
                            continue
                        try:
                            raw = parse_math(part, pr.var, evaluate=False)
                        except ParseError:
                            raw = piece
                        if _is_answer_expr(pr, piece, raw):
                            hit = True
                            break
            except Exception:
                hit, lk = False, None
            line_kind[key] = lk
            if hit and s not in matches:
                matches.append(s)
            if ci == 0 and lk in complete:
                break
    # Roots stated one by one ("- x = 0" and "- x = 5" in a bullet list) add up to the answer.
    if pr.type == "solve" and not matches and len(stated) >= 2:
        if _stated_union_is_answer(pr, [v for _, vs in stated for v in vs]):
            matches.append(" ; ".join(t for t, _ in stated))
    return {"spoiler": bool(matches), "matches": matches}
