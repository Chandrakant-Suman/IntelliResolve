import pytest

from app.agent import Decision, local, turn
from app.config import Settings
from app.store import Store


@pytest.fixture
def setup_case(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "case.db")
    return Store(cfg), cfg


def test_revision(setup_case):
    db, cfg = setup_case
    s = turn(db, cfg, "a", "Need export")
    assert s["questions"]
    s = turn(Store(cfg), cfg, "a", "Existing button fails with error 500", s["id"])
    assert [x["category"] for x in s["history"]] == ["feature", "bug"]
    assert len(db.find("messages", parent=s["id"])) == 3
    with pytest.raises(PermissionError):
        turn(db, cfg, "b", "update", s["id"])


def test_bound(setup_case):
    db, cfg = setup_case
    s = turn(db, cfg, "a", "Something is broken")
    assert turn(db, cfg, "a", "unsure", s["id"])["status"] == "escalated"
    # A product request drafts with explicit unknowns instead of asking forever.
    s = turn(db, cfg, "a", "Improve search")
    s = turn(db, cfg, "a", "unsure", s["id"])
    assert s["status"] == "draft" and "Users" in s["missing"]
    with pytest.raises(ValueError):
        Decision(category="bug", tool="shell", confidence=0.2, reason="invalid")


def test_categories():
    assert {
        local(t).category
        for t in ["duplicate", "improve", "permission", "add", "broken"]
    } == {"duplicate", "enhancement", "configuration", "feature", "bug"}


def test_offline_explanations():
    d = local("Search fails with error 500")
    assert d.category == "bug" and "fail" in d.reason and d.confidence > 0.5
    claim = local("Same issue as the export problem")
    assert claim.category == "duplicate" and claim.question and claim.assumptions
    ai = local("We need AI to improve agent productivity")
    assert ai.question and any("proposed solution" in a for a in ai.assumptions)
    assert local("nothing recognisable here").confidence == 0.3


def test_latest_evidence_outweighs_first_claim():
    assert local("Add a filter").category == "feature"
    revised = local("Add a filter\nActually the existing filter crashes")
    assert revised.category == "bug" and "feature" in revised.alternatives
