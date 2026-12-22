"""Public JSON API of the Line Three engine (see docs/CONTRACT.md and docs/ENGINE.md)."""
from __future__ import annotations

import json
import re

import sympy as sp

from .check import check_solution as _check_solution
from .parse import ParseError, clean_line, normalize, parse_equation, parse_math, to_latex
from .probe import probe as _probe
from .probe import table as _table
from .spoiler import spoiler_check as _spoiler_check

VERSION = "1.1.0"


def engine_info() -> dict:
    return {"name": "line-three-engine", "version": VERSION, "sympy": sp.__version__}


def latex_preview(text: str, var: str = "x") -> dict:
    try:
        s = normalize(clean_line(text or ""))
        m = re.match(r"^\s*(?:[fgyhFGY]\s*'?\s*(?:\(\s*[a-zA-Z]\s*\))?|d\s*[yf]\s*/\s*d\s*[a-z])\s*=\s*(.+)$", s)
        if m:
            s = m.group(1)
        if s.startswith("="):
            s = s[1:].strip()
        from .equations import set_notation
        s = set_notation(s, var)
        if "=" in s:
            from .equations import parse_solve_line
            try:
                line = parse_solve_line(s, var)
                return {"ok": True, "latex": line.latex, "error": None}
            except ParseError:
                pass
        return {"ok": True, "latex": _preview_latex(s, var), "error": None}
    except ParseError as exc:
        return {"ok": False, "latex": "", "error": str(exc)}
    except Exception as exc:
        return {"ok": False, "latex": "", "error": f"I could not read '{text}'. Check the brackets and operators, for example 3(x + 2)^2."}


def _preview_parse(s: str, var: str):
    if "=" in s:
        return parse_equation(s, var, evaluate=False, allow_integrals=True)
    return parse_math(s, var, evaluate=False, allow_integrals=True)


def _preview_latex(s: str, var: str) -> str:
    """LaTeX for the line preview. Also reads ``∫ f dx`` and a constant of integration
    written as K or k, the way the checker reads lines of an integral problem."""
    try:
        return to_latex(_preview_parse(s, var))
    except ParseError:
        used = set(re.findall(r"(?<![A-Za-z])([CcKk])(?![A-Za-z])", s)) - {var}
        if len(used) != 1 or not used <= {"K", "k"}:
            raise
        letter = used.pop()
        lx = to_latex(_preview_parse(re.sub(r"(?<![A-Za-z])%s(?![A-Za-z])" % letter, "C", s), var))
        return re.sub(r"(?<![A-Za-z\\])C(?![A-Za-z])", letter, lx)


def check_solution(problem: dict, steps: list, hint_level: int = 1) -> dict:
    return _check_solution(problem, steps, hint_level)


def probe(problem: dict, steps: list, index: int) -> dict:
    """A number that shows whether line ``index`` agrees with the line above it (see probe.py)."""
    return _probe(problem, steps, index)


def value_table(problem: dict, steps: list) -> dict:
    """Every line evaluated at the same few x, for simplify/expand/factor (see probe.py)."""
    return _table(problem, steps)


def spoiler_check(problem: dict, text: str) -> dict:
    try:
        return _spoiler_check(problem, text)
    except Exception:
        return {"spoiler": False, "matches": []}


def _loads(payload: str) -> dict:
    try:
        p = json.loads(payload)
        return p if isinstance(p, dict) else {}
    except Exception:
        return {}


def check_solution_json(payload: str) -> str:
    p = _loads(payload)
    try:
        level = int(p.get("hint_level", 1))
    except Exception:
        level = 1
    return json.dumps(check_solution(p.get("problem") or {}, p.get("steps") or [], level), ensure_ascii=False)


def latex_preview_json(payload: str) -> str:
    p = _loads(payload)
    return json.dumps(latex_preview(p.get("text", ""), p.get("var", "x")), ensure_ascii=False)


def spoiler_check_json(payload: str) -> str:
    p = _loads(payload)
    return json.dumps(spoiler_check(p.get("problem") or {}, p.get("text", "")), ensure_ascii=False)


def probe_json(payload: str) -> str:
    p = _loads(payload)
    return json.dumps(probe(p.get("problem") or {}, p.get("steps") or [], p.get("index", -1)), ensure_ascii=False)


def value_table_json(payload: str) -> str:
    p = _loads(payload)
    return json.dumps(value_table(p.get("problem") or {}, p.get("steps") or []), ensure_ascii=False)
