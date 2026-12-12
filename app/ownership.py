from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.agent import save, stamp
from app.knowledge import publish


def reminders(db):
    now = datetime.now(UTC)
    for s in db.find("workflows"):
        if s["status"] == "closed":
            continue
        due = datetime.fromisoformat(s["updated"]) + timedelta(days=1)
        if due > now:
            continue
        key = s["id"] + "-" + now.date().isoformat()
        if not db.find("tasks", key=key):
            db.put(
                "tasks",
                key,
                {
                    "id": s["id"],
                    "status": s["status"],
                    "last": now.isoformat(),
                    "next": (now + timedelta(days=1)).isoformat(),
                },
                s["id"],
            )


def follow(db, s, actor, action, note):
    if not note.strip():
        raise ValueError("Supply supporting evidence")
    target = {
        "deliver": "validation",
        "confirm": "closed",
        "reopen": "reopened",
        "block": "blocked",
        "resume": "in progress",
    }[action]
    allowed = {
        "deliver": {"in progress", "review", "escalated", "reopened"},
        "confirm": {"validation"},
        "reopen": {"closed", "validation"},
        "block": {"in progress"},
        "resume": {"blocked"},
    }
    if s["status"] not in allowed[action]:
        raise ValueError("Invalid transition")
    if action in {"confirm", "reopen"} and actor != s["owner"]:
        raise PermissionError()
    db.put(
        "feedback",
        uuid4().hex,
        {"by": actor, "action": action, "note": note, "at": stamp()},
        s["id"],
    )
    if action == "confirm":
        publish(db, s["id"], s["original"] + " | " + note, s["owner"])
    if action == "reopen":
        publish(db, s["id"], "Reopened. Prior outcome disputed. " + note, s["owner"])
    for ticket in db.find("tickets", parent=s["id"]):
        if ticket["id"] == s.get("version"):
            ticket["status"] = target
            db.put("tickets", ticket["id"], ticket, s["id"], replace=True)
    save(db, s, target, actor)
    return s
