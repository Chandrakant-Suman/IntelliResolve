import sqlite3

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from app.config import Settings
from app.main import create_app
from app.providers import Providers, Unavailable
from app.store import Store


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return Settings(_env_file=None, app_env="test", sqlite_path=tmp_path / "test.db")


def test_api(cfg, monkeypatch, capsys):
    with TestClient(create_app(cfg)) as c:
        for route, status in (("/health", "ok"), ("/ready", "ready")):
            r = c.get(route)
            assert r.json() == {
                "status": status,
                "revision": "local",
                "request_id": r.headers["x-request-id"],
            }
        monkeypatch.setattr(c.app.state.store, "ready", lambda: False)
        assert c.get("/ready").status_code == 503
    assert r.headers["x-request-id"] in capsys.readouterr().out


@pytest.mark.parametrize(
    "fields",
    [
        {"database": "mongo"},
        {"max_iterations": 0},
        {"gemini_model": "test"},
        {"app_env": "production"},
        {"daily_requests": -1},
    ],
)
def test_config(fields):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **fields)


def test_restart(cfg):
    s = Store(cfg)
    s.audit("user", "create", "case", "ok")
    s.put("messages", "m", {"text": "hello"}, "case")
    with pytest.raises(sqlite3.IntegrityError):
        s.put("messages", "m", {})
    with pytest.raises(ValueError):
        s.put("audit", "id", {}, replace=True)
    assert Store(cfg).find("audit", parent="case")[0]["action"] == "create"
    assert Store(cfg).find("messages", key="m") == [{"text": "hello"}]


class Answer(BaseModel):
    value: int


def test_fallback(cfg):
    def respond(req):
        if "googleapis" in req.url.host:
            return httpx.Response(429)
        if req.method == "GET":
            return httpx.Response(200, json={"id": "fixture"})
        return httpx.Response(
            200, json={"choices": [{"message": {"content": '{"value":42}'}}]}
        )

    s = Store(cfg)
    with pytest.raises(Unavailable):
        Providers(cfg, s).generate("input", Answer)
    fixture_key = "fixture"
    live = Settings(
        _env_file=None,
        gemini_model="fixture",
        groq_model="fixture",
        gemini_api_key=fixture_key,
        groq_api_key=fixture_key,
        free_tier_confirmed=True,
        daily_requests=2,
    )
    p = Providers(live, s, httpx.MockTransport(respond))
    assert p.generate("input", Answer).value == 42
    with pytest.raises(Unavailable, match="budget"):
        p.generate("input", Answer)
