import pytest

from app.agent import turn
from app.config import Settings
from app.product import approve, compose, contradicts, extract, latest, markdown
from app.store import Store


def basis(doc, section):
    return [(i["text"], i["basis"], i["source"]) for i in doc["sections"][section]]


def test_agent_drafts_prd_from_free_text(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "test.sqlite")
    db = Store(cfg)
    s = turn(db, cfg, "u", "We need AI to improve agent productivity")
    assert s["status"] == "gathering" and "measure" in s["decision"]["question"]
    s = turn(
        db,
        cfg,
        "u",
        "Agents currently spend 10 minutes writing notes after each call. "
        "We want that down to 5 minutes.",
        s["id"],
    )
    assert s["status"] == "pending" and not s["missing"]
    doc = latest(db, s)
    # Stated facts are quoted verbatim with their author.
    assert ("Agents", "stated", "u") in basis(doc, "Users")
    workflow = basis(doc, "Current workflow")
    assert workflow[0][0].startswith("Agents currently spend 10 minutes")
    # The requested technology is recorded as a proposal to challenge, not a need.
    alternatives = [t for t, *_ in basis(doc, "Alternatives")]
    assert any(t.startswith("Requested solution") for t in alternatives)
    assert any("without new software" in t for t in alternatives)
    assert basis(doc, "Functional requirements")[0][1] != "stated"
    # A measurable target is derived only from the stated baseline and target.
    metric = next(t for t, b, _ in basis(doc, "Success metrics") if b == "proposed")
    assert "from 10 to 5 minutes" in metric
    assert "agent proposal" in markdown(doc)
    reply = db.find("messages", parent=s["id"])[-1]["text"]
    assert "ready for an independent approver" in reply and "alternative" in reply


def test_stakeholder_conflict_blocks_and_resolves(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "test.sqlite")
    db = Store(cfg)
    s = turn(db, cfg, "u", "We need AI to improve agent productivity")
    s = turn(db, cfg, "u", "Agents spend 10 minutes on notes, target 5", s["id"])
    compose(db, s, cfg, "pm", "Notes must stay private to the agent by default.")
    old = s["version"]
    compose(db, s, cfg, "lead", "Notes must be public to the whole team by default.")
    assert s["status"] == "conflict"
    doc = latest(db, s)
    texts = [i["text"] for i in doc["conflicts"][0]["items"]]
    assert texts == [
        "Notes must stay private to the agent by default.",
        "Notes must be public to the whole team by default.",
    ]
    assert "Blocked decisions" in markdown(doc)
    with pytest.raises(ValueError):
        approve(db, s, "lead", old, "ok")
    with pytest.raises(ValueError):
        approve(db, s, "approver", s["version"], "ok")
    compose(
        db,
        s,
        cfg,
        "pm",
        "Private by default; an agent can share a note after confirming.",
        resolution=True,
    )
    assert s["status"] == "pending"
    resolved = latest(db, s)["resolved"][0]
    assert len(resolved["items"]) == 2 and resolved["by"] == "pm"
    with pytest.raises(PermissionError):
        approve(db, s, "pm", s["version"], "ok")  # author of the version
    with pytest.raises(PermissionError):
        approve(db, s, "u", s["version"], "ok")  # requester
    approve(db, s, "lead", s["version"], "accepted")
    tickets = db.find("tickets", parent=s["id"])
    assert s["status"] == "in progress" and len(tickets) == 1
    assert "Private by default" in tickets[0]["title"]
    assert "Given" in tickets[0]["criteria"]
    with pytest.raises(ValueError):
        approve(db, s, "lead", s["version"], "repeat")
    # New material information after approval requires renewed approval.
    compose(db, s, cfg, "u", "Supervisors must be able to audit shared notes.")
    assert s["status"] == "pending"
    assert db.find("tickets", parent=s["id"])[0]["status"] == "needs re-approval"


def test_extract_and_contradiction_rules():
    found = extract("Managers want a weekly export. Not needed: PDF output.", "pm")
    sections = {section for section, _ in found}
    assert {"Users", "Functional requirements", "Non-goals"} <= sections
    assert contradicts(
        "Export must include pending rows", "Export must exclude pending rows"
    )
    assert contradicts("Reply within 5 minutes", "Reply within 10 minutes")
    assert not contradicts("Notes must be private", "Reports must be public")
    assert not contradicts("Add a weekly export", "Add a monthly digest email")
