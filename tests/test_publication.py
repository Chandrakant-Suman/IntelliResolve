import httpx
import pytest

from app.agent import turn
from app.config import Settings
from app.engineering import inspect_case, validate_patch
from app.github import publish_review, target
from app.store import Store


def test_sandbox_only(tmp_path):
    cfg = Settings(
        _env_file=None,
        sqlite_path=tmp_path / "test.db",
        sandbox_mode="fixture",
        github_owner="example",
        github_sandbox_repo="IntelliResolve",
        github_token=str(tmp_path.name),
    )
    assert not target(cfg)
    cfg.github_sandbox_repo = "example-sandbox"
    db = Store(cfg)
    s = turn(db, cfg, "alice", "collection mismatch 250", investigate=inspect_case)
    ref = s["evidence"][0]
    validate_patch(db, s, "reviewer", ref)
    calls = []

    def fixture(req):
        calls.append(req.url.path)
        return httpx.Response(
            200,
            json={
                "full_name": target(cfg),
                "default_branch": "main",
                "object": {"sha": "base"},
                "content": "cGFpZAo=",
                "sha": "blob",
                "html_url": "https://example.invalid/review",
            },
        )

    for _ in range(2):
        result = publish_review(
            db, cfg, s, "admin", "pull", ref, httpx.MockTransport(fixture)
        )
        assert result["url"].endswith("review")
    assert sum(x.endswith("/pulls") for x in calls) == 1
    with pytest.raises(PermissionError):
        publish_review(db, cfg, s, "alice", "pull", ref)
