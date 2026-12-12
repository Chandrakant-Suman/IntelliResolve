import pytest

from app.agent import turn
from app.config import Settings
from app.product import FIELDS, approve, draft, markdown
from app.store import Store


def test_stakeholders(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "test.sqlite")
    db = Store(cfg)
    s = turn(db, cfg, "u", "We need AI to improve agent productivity")
    assert s["status"] == "gathering"
    s = turn(
        db, cfg, "u", "Agents currently spend 10 minutes on notes, target 5", s["id"]
    )
    assert s["status"] == "discovery"
    first = db.find("prds", parent=s["id"])[0]
    assert "10 minutes" in markdown(first)
    assert "Measure" not in first["fields"]
    for field in FIELDS[:7]:
        if field != "Problem":
            draft(db, s, "pm", field, "private notes")
    old = s["version"]
    draft(db, s, "lead", "Requirement", "public notes")
    assert s["status"] == "conflict"
    assert "public notes" in markdown(db.find("prds", parent=s["id"])[-1])
    with pytest.raises(ValueError):
        approve(db, s, "lead", old, "ok")
    draft(db, s, "pm", "Requirement", "private notes", resolve=True)
    with pytest.raises(PermissionError):
        approve(db, s, "pm", s["version"], "ok")
    approve(db, s, "lead", s["version"], "accepted")
    assert len(db.find("tickets", parent=s["id"])) == 1
    with pytest.raises(ValueError):
        approve(db, s, "lead", s["version"], "repeat")
