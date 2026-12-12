import sqlite3
from contextlib import closing

import httpx
import pytest
from pydantic import ValidationError

from app.agent import Decision
from app.config import Settings
from app.github import SANDBOX, sync_publications
from app.providers import Providers
from app.store import Store
from evaluation.live import evaluate
from scripts.copy_to_atlas import copy_records


def test_live_opt_in_and_status_refresh(tmp_path):
    cfg = Settings(sqlite_path=tmp_path / "test.db", sandbox_github_token=tmp_path.name)
    db = Store(cfg)
    with pytest.raises(ValueError):
        evaluate(cfg, db)
    url = f"https://github.com/{SANDBOX}/pull/1"
    db.put("approvals", "ref", {"target": SANDBOX, "url": url, "ref": "case"})
    db.put(
        "approvals",
        "ignored",
        {"target": SANDBOX, "url": "https://example.invalid", "ref": "other"},
    )

    def fixture(req):
        assert req.method == "GET" and req.url.path == f"/repos/{SANDBOX}/pulls/1"
        return httpx.Response(
            200, json={"html_url": url, "state": "open", "draft": True}
        )

    for _ in range(2):
        assert sync_publications(db, cfg, httpx.MockTransport(fixture)) == 1
    assert db.find("remote", key=url)[0]["draft"]
    assert len(db.find("audit", parent="case")) == 1


def test_namespaced_groq_fallback(tmp_path):
    cfg = Settings(
        sqlite_path=tmp_path / "db",
        free_tier_confirmed=True,
        gemini_model="primary",
        gemini_api_key=tmp_path.name,
        groq_model="org/secondary",
        groq_api_key=tmp_path.name,
    )

    def handler(request):
        if request.url.host == "generativelanguage.googleapis.com":
            return httpx.Response(404)
        if request.method == "GET":
            assert request.url.path.endswith("/models")
            return httpx.Response(
                200, json={"data": [{"id": "org/secondary", "active": True}]}
            )
        assert request.url.path.endswith("/chat/completions")
        return httpx.Response(
            200,
            json={
                "usage": {"total_tokens": 37},
                "choices": [
                    {
                        "message": {
                            "content": '{"category":"feature","reason":"New capability","confidence":0.7}'
                        }
                    }
                ],
            },
        )

    p = Providers(cfg, Store(cfg), httpx.MockTransport(handler))
    assert p.generate("test", Decision).category == "feature"
    assert p.attempts == ["gemini", "groq"] and p.provider == "groq" and p.tokens == 37
    for model in ("../model", "a/b/c", "a/..", "a?b"):
        with pytest.raises(ValidationError):
            Settings(groq_model=model, groq_api_key=tmp_path.name)


def test_copy_is_repeatable_without_overwrites(tmp_path):
    class Destination:
        row = None

        def update_one(self, identity, change, *, upsert):
            assert upsert
            if self.row is None:
                self.row = change["$setOnInsert"]

        def find_one(self, identity, projection):
            return self.row

        def count_documents(self, query):
            return 1

    db = Store(Settings(sqlite_path=tmp_path / "db"))
    db.put("messages", "test", {"text": "original"})
    dest = Destination()
    with closing(sqlite3.connect(db.path)) as source:
        for _ in range(2):
            assert copy_records(source, dest) == {"messages": 1}
        dest.row["data"]["text"] = "newer"
        with pytest.raises(RuntimeError):
            copy_records(source, dest)
        assert dest.row["data"]["text"] == "newer"
