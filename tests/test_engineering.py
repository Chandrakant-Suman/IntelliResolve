import pytest

from app.agent import turn
from app.config import Settings
from app.engineering import inspect_case, validate_patch
from app.store import Store


@pytest.mark.parametrize(
    "subject,status", [("collection", "review"), ("report", "escalated")]
)
def test_resolution(tmp_path, subject, status):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "db", sandbox_mode="fixture")
    db = Store(cfg)
    s = turn(
        db, cfg, "u", subject + " incorrect 250 expected 150", investigate=inspect_case
    )
    assert s["status"] == "awaiting approval"
    with pytest.raises(ValueError):
        validate_patch(db, s, "admin", "old")
    result = validate_patch(db, s, "admin", s["evidence"][0])
    assert result["status"] == status
    if status == "escalated":
        assert len(result["validation"]) == 2


def test_policy(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "db", sandbox_mode="fixture")
    db = Store(cfg)
    s = turn(
        db,
        cfg,
        "u",
        "The system is not allowing agents to call customers after 7 PM. Please fix this.",
        investigate=inspect_case,
    )
    assert [h["category"] for h in s["history"]] == ["bug", "configuration"]
    assert "Intentional" in s["decision"]["reason"]
