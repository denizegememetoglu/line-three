"""The web app shows a committed verdict on first load; it must be exactly what the engine says today."""

import importlib.util
import json
from pathlib import Path

from line_three_engine import api

WEB = Path(__file__).resolve().parents[2] / "web"


def _generator():
    spec = importlib.util.spec_from_file_location("make_example", WEB / "scripts" / "make-example.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_committed_example_matches_the_engine():
    example, prompts = _generator().build()
    assert json.loads((WEB / "src" / "data" / "example.json").read_text()) == example
    assert json.loads((WEB / "src" / "data" / "prompt-latex.json").read_text()) == prompts


def test_an_answer_only_checker_would_pass_the_example():
    example, _ = _generator().build()
    final = api.check_solution(example["problem"], example["lines"][-1:])
    assert final["final_status"] == "correct"


def test_the_example_is_wrong_first_on_line_three():
    example, _ = _generator().build()
    for result in example["results"]:
        assert result["first_error_index"] == 2
        assert result["steps"][3]["status"] == "not_checked"
