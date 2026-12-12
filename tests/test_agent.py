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
    s = turn(db, cfg, "a", "Improve search")
    assert turn(db, cfg, "a", "unsure", s["id"])["status"] == "escalated"
    with pytest.raises(ValueError):
        Decision(category="bug", tool="shell", confidence=0.2, reason="invalid")


def test_categories():
    assert {
        local(t).category
        for t in ["duplicate", "improve", "permission", "add", "broken"]
    } == {"duplicate", "enhancement", "configuration", "feature", "bug"}
