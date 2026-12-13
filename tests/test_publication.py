import base64
import json

import httpx
import pytest

from app.agent import turn
from app.config import Settings
from app.engineering import inspect_case, validate_patch
from app.github import BASELINE, SANDBOX, SANDBOX_ID, publish_review, target
from app.repair import LEDGER
from app.store import Store


@pytest.mark.parametrize(
    ("owner", "name"),
    [
        ("Chandrakant-Suman", "IntelliResolve"),
        ("Chandrakant-Suman", "other-sandbox"),
        ("other", "IntelliResolve-Sandbox"),
    ],
)
def test_reject_other_repositories(owner, name):
    with pytest.raises(ValueError):
        Settings(_env_file=None, github_owner=owner, github_sandbox_repo=name)


def test_no_ambient_developer_token(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "fixture")
    assert not target(Settings(_env_file=None))


def test_sandbox_only(tmp_path):
    cfg = Settings(
        _env_file=None,
        sqlite_path=tmp_path / "test.db",
        sandbox_mode="fixture",
        sandbox_github_token=str(tmp_path.name),
    )
    assert target(cfg) == "Chandrakant-Suman/IntelliResolve-Sandbox"
    db = Store(cfg)
    s = turn(db, cfg, "alice", "collection mismatch 250", investigate=inspect_case)
    ref = s["evidence"][0]
    validate_patch(db, s, "reviewer", ref, cfg)
    calls = []

    def fixture(req):
        assert req.url.host == "api.github.com"
        assert req.url.path.startswith("/repos/" + SANDBOX)
        calls.append(req.url.path)
        if req.method != "GET":
            data = json.loads(req.content)
            if req.url.path.endswith("/pulls"):
                assert (
                    data["draft"]
                    and data["base"] == "main"
                    and data["head"] == "fix/collections-" + ref
                )
            elif req.url.path.endswith("/git/refs"):
                assert data["ref"] == "refs/heads/fix/collections-" + ref
            else:
                assert req.method == "PUT" and req.url.path.endswith(
                    "/contents/sandbox/ledger.py"
                )
                assert data["branch"] == "fix/collections-" + ref
                patched = base64.b64decode(data["content"]).decode()
                assert patched == s["patch"]["file"] and ".values()" in patched
        return httpx.Response(
            200,
            json={
                "full_name": target(cfg),
                "id": SANDBOX_ID,
                "default_branch": "main",
                "object": {"sha": BASELINE},
                "content": base64.b64encode(LEDGER.read_bytes()).decode(),
                "sha": "blob",
                "html_url": "https://example.invalid/review",
            },
        )

    for mismatch, exception in [
        ({"id": 1494213642}, PermissionError),
        ({"object": {"sha": "changed"}}, ValueError),
    ]:

        def changed(req, override=mismatch):
            assert req.method == "GET"
            return httpx.Response(200, json=fixture(req).json() | override)

        with pytest.raises(exception):
            publish_review(
                db, cfg, s, "admin", "pull", ref, httpx.MockTransport(changed)
            )

    for _ in range(2):
        result = publish_review(
            db, cfg, s, "admin", "pull", ref, httpx.MockTransport(fixture)
        )
        assert result["url"].endswith("review")
    assert sum(x.endswith("/pulls") for x in calls) == 1
    with pytest.raises(PermissionError):
        publish_review(db, cfg, s, "alice", "pull", ref)
