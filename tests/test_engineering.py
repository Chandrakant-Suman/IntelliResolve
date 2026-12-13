import pytest

from app.agent import turn
from app.config import Settings
from app.engineering import inspect_case, reported_hour, validate_patch
from app.knowledge import publish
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
    evidence = db.find("evidence", key=s["evidence"][0], parent=s["id"])[0]
    # The proposal is a generated code change to the real sandbox function.
    assert evidence["proposal"]["diff"].startswith("--- a/sandbox/ledger.py")
    assert evidence["actual"] in (250, 280) and evidence["expected"] == 150
    with pytest.raises(ValueError):
        validate_patch(db, s, "admin", "old", cfg)
    result = validate_patch(db, s, "admin", s["evidence"][0], cfg)
    assert result["status"] == status
    first = result["validation"][0]
    assert first["results"][0]["name"] == "reported reproduction"
    if status == "review":
        assert first["passed"] and "def collections_total" in result["patch"]["file"]
    else:
        # The first candidate fails a trusted case; no rule exists, so no guess.
        assert not first["passed"] and "reversed payment" in first["reason"]
        assert "business rule" in result["escalation"]["next_step"]
        assert "patch" not in result


def test_failed_fix_recovers_after_rule_is_documented(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "db", sandbox_mode="fixture")
    db = Store(cfg)
    publish(db, "Finance rule", "A reversal cancels the original paid transaction.")
    s = turn(db, cfg, "u", "report shows 280 not 150", investigate=inspect_case)
    result = validate_patch(db, s, "approver", s["evidence"][0], cfg)
    assert [a["passed"] for a in result["validation"]] == [False, True]
    assert "reversal" in result["validation"][1]["hypothesis"].lower()
    assert result["status"] == "review"
    assert "reversed" in result["patch"]["file"]


def test_attempt_limit_escalates(tmp_path):
    cfg = Settings(
        _env_file=None,
        sqlite_path=tmp_path / "db",
        sandbox_mode="fixture",
        max_patch_attempts=1,
    )
    db = Store(cfg)
    publish(db, "Finance rule", "A reversal cancels the original paid transaction.")
    s = turn(db, cfg, "u", "report shows 280 not 150", investigate=inspect_case)
    result = validate_patch(db, s, "approver", s["evidence"][0], cfg)
    assert len(result["validation"]) == 1 and result["status"] == "escalated"
    assert "Attempt limit of 1" in result["escalation"]["next_step"]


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
