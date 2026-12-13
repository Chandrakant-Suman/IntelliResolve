"""Sign-in throttling and categorized log streams."""

import json
import logging

from fastapi.testclient import TestClient

from app.config import Settings
from app.events import configure, event, logger
from app.main import create_app
from app.security import Login, create_user


def account(name: str, word: str = "") -> dict:
    """Synthetic credentials derived from the account name, as in test_api."""
    return {"name": name, "password": (word or name) * 4}


def test_login_throttling(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "t.db", app_env="test")
    with TestClient(create_app(cfg)) as c:
        good = account("dana")
        create_user(c.app.state.store, Login(**good), "requester")
        bad = account("dana", "nope")
        assert [c.post("/login", json=bad).status_code for _ in range(5)] == [401] * 5
        # Even the right password is refused while the account is locked.
        locked = c.post("/login", json=good)
        assert locked.status_code == 429 and locked.headers["Retry-After"] == "900"
        outcomes = [a["outcome"] for a in c.app.state.store.find("audit")]
        assert outcomes.count("rejected") == 5 and "throttled" in outcomes
        # Another account from the same client is unaffected below the client limit.
        other = account("erin")
        create_user(c.app.state.store, Login(**other), "pm")
        ok = c.post("/login", json=other)
        assert ok.status_code == 200


def test_log_categories(tmp_path):
    try:
        configure("INFO", hosted=False, directory=tmp_path)
        event("sandbox_read", tool="collections", workflow_id="w1", secret="x")
        event("provider_response", provider="groq", tokens=12)
        event("login", logging.WARNING, status="rejected")
        event("request_failed", logging.ERROR, request_id="r1")
        for handler in logger.handlers:
            handler.flush()

        def names(stream):
            lines = (tmp_path / f"{stream}.jsonl").read_text().splitlines()
            return [json.loads(line)["event"] for line in lines]

        assert len(names("application")) == 4
        assert names("tools") == ["sandbox_read"]
        assert names("agent") == ["provider_response"]
        assert names("audit") == ["login"]
        assert names("errors") == ["request_failed"]
        assert "secret" not in (tmp_path / "tools.jsonl").read_text()
    finally:
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()
