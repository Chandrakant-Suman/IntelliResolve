"""Safety and behaviour of generated fixes."""

import pytest

from app.config import Settings
from app.providers import Providers
from app.repair import Patch, check, execute, next_candidate, offline_candidate
from app.store import Store

CASES = [{"name": "one", "rows": [["a", 2, "paid"]], "expected": 2}]


@pytest.mark.parametrize(
    "source,reason",
    [
        ("import os\ndef report_total(rows):\n    return 0", "exactly one function"),
        ("def report_total(rows):\n    import os\n    return 0", "Import"),
        ("def report_total(rows):\n    return open('x')", "open"),
        ("def report_total(rows):\n    return rows.__class__", "__class__"),
        ("def report_total(rows):\n    return getattr(rows, 'x')", "getattr"),
        ("def report_total(rows):\n    return __builtins__", "__builtins__"),
        ("def other(rows):\n    return 0", "exactly one function"),
        ("def report_total(rows, extra):\n    return 0", "exactly one function"),
        ("def report_total(rows):\n    return (", "Syntax error"),
    ],
)
def test_static_check_rejects_unsafe_code(source, reason):
    assert reason in check(source, "report_total")


def test_isolated_execution_contains_failures():
    ok = "def report_total(rows):\n    return sum(r[1] for r in rows)"
    assert execute(ok, "report_total", CASES, 5)["passed"]
    loop = "def report_total(rows):\n    while True:\n        pass"
    assert "Timed out" in execute(loop, "report_total", CASES, 1)["reason"]
    crash = "def report_total(rows):\n    return rows[5]"
    result = execute(crash, "report_total", CASES, 5)
    assert not result["passed"] and "IndexError" in result["results"][0]["error"]
    # Builtins outside the allowlist do not exist inside the runner.
    hidden = "def report_total(rows):\n    return print(rows)"
    assert (
        "NameError" in execute(hidden, "report_total", CASES, 5)["results"][0]["error"]
    )


def test_offline_search_stays_inside_its_competence():
    odd = "def report_total(rows):\n    total = 0\n    return total"
    candidate, reason = offline_candidate("report_total", odd, {"rows": []}, [], [])
    assert candidate is None and "outside the offline search space" in reason


def test_model_asks_for_rule_instead_of_guessing(tmp_path, monkeypatch):
    cfg = Settings(
        _env_file=None, sqlite_path=tmp_path / "db", free_tier_confirmed=True
    )

    def ask(self, prompt, schema):
        return Patch(
            hypothesis="Reversal semantics unknown",
            needs_rule=True,
            question="Should a reversal cancel the original payment?",
        )

    monkeypatch.setattr(Providers, "generate", ask)
    evidence = {"rows": [["a", 5, "paid"]], "expected": 5, "actual": 5}
    candidate, reason = next_candidate(cfg, Store(cfg), "report", evidence, [], [])
    assert candidate is None and reason.startswith("Should a reversal")


def test_unsafe_model_code_is_never_run(tmp_path, monkeypatch):
    cfg = Settings(
        _env_file=None, sqlite_path=tmp_path / "db", free_tier_confirmed=True
    )

    def unsafe(self, prompt, schema):
        return Patch(
            hypothesis="read the environment",
            source="def report_total(rows):\n    import os\n    return len(os.environ)",
        )

    monkeypatch.setattr(Providers, "generate", unsafe)
    evidence = {"rows": [["a", 5, "paid"]], "expected": 5, "actual": 5}
    candidate, _ = next_candidate(cfg, Store(cfg), "report", evidence, [], [])
    assert "Import" in candidate["check"] and candidate["diff"] == ""
