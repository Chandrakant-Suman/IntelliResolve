from app.agent import Decision, turn
from app.config import Settings
from app.engineering import inspect_case, validate_patch
from app.product import Draft, DraftItem, latest
from app.providers import Providers, Unavailable
from app.repair import Patch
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
        if schema is Patch:
            assert '"actual": 250' in prompt and "collections_total" in prompt
            return Patch(
                hypothesis="Each transaction ID must be counted once",
                source=(
                    "def collections_total(rows):\n"
                    "    seen = {}\n"
                    "    for tx, amount, status, *_ in rows:\n"
                    '        if status == "paid":\n'
                    "            seen[tx] = amount\n"
                    "    return sum(seen.values())\n"
                ),
            )
        assert "Quarterly collections" in prompt and schema is Decision
        return Decision(
            category="bug", confidence=0.7, reason="Totals differ", tool="collections"
        )

    monkeypatch.setattr(Providers, "generate", select)
    resumed = turn(
        Store(cfg), cfg, "tester", "Expected 150, saw 250", pending["id"], inspect_case
    )
    assert resumed["status"] == "awaiting approval"
    evidence = db.find("evidence", parent=pending["id"])
    assert len(evidence) == 1
    proposal = evidence[0]["proposal"]
    assert proposal["generator"] == "model" and "seen[tx] = amount" in proposal["diff"]
    result = validate_patch(
        Store(cfg), resumed, "approver", resumed["evidence"][0], cfg
    )
    assert result["status"] == "review" and result["validation"][0]["passed"]


def test_quote_validation(tmp_path, monkeypatch):
    cfg = Settings(
        _env_file=None, sqlite_path=tmp_path / "test.db", free_tier_confirmed=True
    )
    db = Store(cfg)

    def generate(self, prompt, schema):
        if schema is Decision:
            return Decision(
                category="enhancement",
                confidence=0.6,
                reason="User asks for faster lookup",
            )
        return Draft(
            items=[
                # Quoted from the requester, so it may be recorded as stated.
                DraftItem(
                    section="Objectives",
                    text="Find notes faster",
                    basis="stated",
                    quote="find notes faster",
                ),
                # Unsupported "fact": no quote, so it must become a proposal.
                DraftItem(
                    section="Success metrics", text="99% adoption", basis="stated"
                ),
                DraftItem(section="Unknown section", text="ignored", basis="proposed"),
            ]
        )

    monkeypatch.setattr(Providers, "generate", generate)
    s = turn(db, cfg, "tester", "Help agents find notes faster")
    doc = latest(db, s)
    assert doc["mode"] == "model"
    metrics = {i["text"]: i["basis"] for i in doc["sections"]["Success metrics"]}
    assert metrics["99% adoption"] == "proposed"
    objectives = {i["text"]: i["basis"] for i in doc["sections"]["Objectives"]}
    assert objectives["Find notes faster"] == "stated"
    assert all(
        i["text"] != "ignored" for entries in doc["sections"].values() for i in entries
    )
