from app.agent import Decision, turn
from app.config import Settings
from app.engineering import inspect_case
from app.providers import Providers, Unavailable
from app.store import Store


def test_model_resume(tmp_path, monkeypatch):
    cfg = Settings(
        _env_file=None,
        sqlite_path=tmp_path / "test.db",
        app_env="test",
        free_tier_confirmed=True,
        sandbox_mode="fixture",
    )
    db = Store(cfg)

    def fail(*args):
        raise Unavailable("Fixture quota reached")

    monkeypatch.setattr(Providers, "generate", fail)
    pending = turn(
        db, cfg, "tester", "Quarterly collections look off", investigate=inspect_case
    )
    assert pending["status"] == "deferred"

    def select(self, prompt, schema):
        assert "Quarterly collections" in prompt and schema is Decision
        return Decision(
            category="bug", confidence=0.7, reason="Totals differ", tool="collections"
        )

    monkeypatch.setattr(Providers, "generate", select)
    resumed = turn(
        Store(cfg), cfg, "tester", "Expected 150, saw 250", pending["id"], inspect_case
    )
    assert resumed["status"] == "awaiting approval"
    assert len(db.find("evidence", parent=pending["id"])) == 1


def test_quote_validation(tmp_path, monkeypatch):
    cfg = Settings(
        _env_file=None, sqlite_path=tmp_path / "test.db", free_tier_confirmed=True
    )
    db = Store(cfg)

    def propose(*args):
        return Decision(
            category="enhancement",
            confidence=0.6,
            reason="User asks for faster lookup",
            proposed_fields={"Users": "agents", "Measure": "99%", "unused": "unused"},
        )

    monkeypatch.setattr(Providers, "generate", propose)
    s = turn(db, cfg, "tester", "Help agents find notes faster")
    fields = db.find("prds", parent=s["id"])[0]["fields"]
    assert fields["Users"] == "agents"
    assert "Measure" not in fields and "unused" not in fields
