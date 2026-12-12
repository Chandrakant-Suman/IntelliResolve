from app.agent import turn
from app.config import Settings
from app.knowledge import retrieve
from app.ownership import follow, reminders
from app.store import Store


def test_owner(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "test.db")
    db = Store(cfg)
    s = turn(db, cfg, "u", "export error 400")
    s["updated"] = "2025-01-01T00:00:00+00:00"
    db.put("workflows", s["id"], s, "u", replace=True)
    reminders(db)
    reminders(db)
    assert len(db.find("tasks")) == 1
    follow(db, s, "dev", "deliver", "validated")
    follow(db, s, "u", "confirm", "export succeeded")
    assert retrieve(db, "u", "export")
    assert not retrieve(db, "b", "export")
    assert turn(db, cfg, "u", "export error 400")["duplicates"]
    follow(db, s, "u", "reopen", "export failing")
    assert retrieve(db, "u", "export")[0]["version"] == 2
