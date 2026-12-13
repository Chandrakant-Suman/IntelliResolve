import pytest

from app.agent import turn
from app.config import Settings
from app.engineering import inspect_case, reported_hour, validate_patch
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


@pytest.mark.parametrize(
    "text,hour",
    [
        ("cannot call after 7 PM", 19),
        ("blocked at 6:30 pm", 18),
        ("calls fail from 19:00", 19),
        ("calls fail at 9am", 9),
        ("calls fail in the evening", 19),
    ],
)
def test_reported_hour(text, hour):
    assert reported_hour(text) == hour


def test_policy_not_reproduced_before_cutoff(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "db", sandbox_mode="fixture")
    s = turn(
        Store(cfg),
        cfg,
        "u",
        "Agents cannot call customers after 6 PM",
        investigate=inspect_case,
    )
    # The sandbox allows 18:00, so the claim is not confirmed and stays a bug.
    assert s["decision"]["category"] == "bug"
    assert "not reproduced at 18:00" in s["decision"]["reason"]


def test_whatsapp_configuration(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "db", sandbox_mode="fixture")
    db = Store(cfg)
    s = turn(
        db,
        cfg,
        "u",
        "Customers are not receiving WhatsApp messages since Monday, 2 complaints",
        investigate=inspect_case,
    )
    assert [h["category"] for h in s["history"]] == ["bug", "configuration"]
    assert s["status"] == "review"
    evidence = db.find("evidence", key=s["evidence"][-1], parent=s["id"])[0]
    assert evidence["api"] == {
        "delivered": 1,
        "queued": 2,
        "template_configured": False,
        "would_send": 0,
    }
    assert "template_id missing" in evidence["log"]
    assert "does not change configuration" in evidence["recommendation"]
