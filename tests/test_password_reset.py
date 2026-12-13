"""Private password reset from the command line."""

import pytest
from fastapi.testclient import TestClient

from app import security
from app.config import Settings
from app.main import create_app


def typed(monkeypatch, *values):
    answers = iter(values)
    monkeypatch.setattr(security, "getpass", lambda prompt="": next(answers))


def test_reset_changes_the_password_without_logging_it(tmp_path, monkeypatch):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "t.db", app_env="test")
    old, new = "first" * 3, "second" * 3
    with TestClient(create_app(cfg)) as c:
        db = c.app.state.store
        typed(monkeypatch, old, old)
        assert "Created dana" in security.main(["dana", "pm"], db)
        audit_before = len(db.find("audit"))

        typed(monkeypatch, new, new)
        message = security.main(["dana", "--reset"], db)
        assert "Password changed for dana" in message and new not in message
        assert len(db.find("audit")) == audit_before  # no audit of the reset
        stored = db.find("users", key="dana")[0]
        assert stored["role"] == "pm" and new not in str(stored)

        assert (
            c.post("/login", json={"name": "dana", "password": old}).status_code == 401
        )
        assert (
            c.post("/login", json={"name": "dana", "password": new}).status_code == 200
        )


def test_reset_refuses_mistakes(tmp_path, monkeypatch):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "t.db", app_env="test")
    with TestClient(create_app(cfg)) as c:
        db = c.app.state.store
        typed(monkeypatch, "first" * 3, "first" * 3)
        security.main(["erin", "engineer"], db)
        before = db.find("users", key="erin")[0]["hash"]
        typed(monkeypatch, "second" * 3, "different" * 2)
        with pytest.raises(SystemExit, match="do not match"):
            security.main(["erin", "--reset"], db)
        typed(monkeypatch, "short", "short")
        with pytest.raises(SystemExit, match="12-128"):
            security.main(["erin", "--reset"], db)
        assert db.find("users", key="erin")[0]["hash"] == before
        typed(monkeypatch, "third" * 3, "third" * 3)
        with pytest.raises(ValueError, match="No such account"):
            security.main(["nobody", "--reset"], db)
        with pytest.raises(SystemExit):
            security.main(["erin", "pm", "--reset"], db)  # create and reset together
