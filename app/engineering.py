import difflib
import inspect
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient

from app.agent import save, stamp
from app.events import event
from app.github import BASELINE, SANDBOX
from sandbox.service import dispatch, service, total

TOOLS = {"collections": "paid", "report": "all", "dialer": None, "whatsapp": None}
SANDBOX_DIR = Path(__file__).resolve().parent.parent / "sandbox"


def reported_hour(text: str, default: int = 19) -> int:
    """Read the blocked hour from claims such as "after 7 PM" or "at 19:30"."""
    match = re.search(r"\b(\d{1,2})(?::\d{2})?\s*(am|pm)\b", text, re.IGNORECASE)
    if match:
        hour = int(match[1]) % 12
        return hour + 12 if match[2].lower() == "pm" else hour
    match = re.search(r"\b([01]?\d|2[0-3]):[0-5]\d\b", text)
    return int(match[1]) if match else default


def inspect_case(db, state, cfg, *, cutoff=19, policy=19):
    tool = state["decision"]["tool"]
    if (
        tool not in TOOLS
        or cfg.sandbox_mode != "fixture"
        or state["status"] != "investigating"
    ):
        raise PermissionError()
    event("sandbox_read", tool=tool, workflow_id=state["id"])
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "fixture.sqlite"
        log = Path(tmp) / "service.log"
        hour = reported_hour(state.get("summary") or state["original"])
        endpoint = {"dialer": f"/calls/{hour}", "whatsapp": "/deliveries"}
        with TestClient(service(path, log, cutoff, policy)) as client:
            result = client.get(endpoint.get(tool, "/totals")).raise_for_status().json()
        source = {"dialer": service, "whatsapp": dispatch}.get(tool, total)
        evidence = {
            "scope": "Synthetic reproduction only",
            "repository": SANDBOX,
            "fixture_revision": BASELINE,
            "api": result,
            "log": log.read_text(),
            "source": inspect.getsource(source),
        }
        target = "review"
        if tool == "whatsapp":
            settings = json.loads((SANDBOX_DIR / "whatsapp.json").read_text())
            with closing(sqlite3.connect(path)) as dbfile:
                rows = dbfile.execute("SELECT * FROM delivery").fetchall()
            evidence.update(rows=rows, configuration=settings)
            if result["queued"] and not result["template_configured"]:
                category = "configuration"
                reason = (
                    f"WhatsApp template_id is not configured, so {result['queued']} "
                    "queued messages are never dispatched"
                )
                evidence["recommendation"] = (
                    "An admin must set the approved template ID. "
                    "The agent does not change configuration."
                )
            else:
                category = state["decision"]["category"]
                reason = "Delivery failure not reproduced in the sandbox"
            state["decision"].update(category=category, reason=reason)
            state["history"].append(
                {**state["decision"], "at": stamp(), "source": "sandbox configuration"}
            )
            evidence["finding"] = reason
        elif tool == "dialer":
            evidence["hour"] = hour
            category = (
                "configuration"
                if result["cutoff"] != result["policy"] or not result["allowed"]
                else "bug"
            )
            reason = (
                "Configured cutoff differs from policy"
                if cutoff != policy
                else (
                    f"Intentional policy restriction: calls stop at {policy}:00"
                    if not result["allowed"]
                    else f"Reported denial not reproduced at {hour}:00"
                )
            )
            state["decision"].update(category=category, reason=reason)
            state["history"].append(
                {**state["decision"], "at": stamp(), "source": "sandbox policy"}
            )
            evidence["finding"] = reason
        else:
            with closing(sqlite3.connect(path)) as dbfile:
                rows = dbfile.execute("SELECT tx,amount,status FROM ledger").fetchall()
                expected = dbfile.execute(
                    "SELECT SUM(amount) FROM (SELECT DISTINCT tx,amount FROM ledger WHERE status='paid')"
                ).fetchone()[0]
            evidence.update(rows=rows, expected=expected, actual=result[tool])
            if expected != result[tool]:
                evidence["finding"] = "Repeated transaction IDs inflate the total" + (
                    " and pending rows are included" if tool == "report" else ""
                )
                modes = ["unique"] if tool == "collections" else ["paid", "unique"]
                evidence["proposal"] = modes
                evidence["diffs"] = [
                    "".join(
                        difflib.unified_diff(
                            [TOOLS[tool] + "\n"],
                            [m + "\n"],
                            fromfile=tool + ".mode",
                            tofile=tool + ".mode",
                        )
                    )
                    for m in modes
                ]
                target = "awaiting approval"
    ref = uuid4().hex
    db.put("evidence", ref, evidence, state["id"])
    state["evidence"].append(ref)
    save(db, state, target, "agent")
    return state


def validate_patch(db, s, actor, ref):
    if s["status"] != "awaiting approval" or s["evidence"][-1] != ref:
        raise ValueError("Stale patch")
    report = db.find("evidence", key=ref, parent=s["id"])[0]
    db.put(
        "approvals", ref, {"actor": actor, "action": "test patch", "ref": ref}, s["id"]
    )
    results = []
    for candidate in report["proposal"][:2]:
        if candidate not in {"unique", "paid"}:
            raise ValueError("Invalid strategy")
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for key in ("report", "collections"):
                (directory / (key + ".mode")).write_text(TOOLS[key])
            tool = s["decision"]["tool"]
            mode = directory / (tool + ".mode")
            mode.write_text(candidate)
            with TestClient(
                service(
                    directory / "test.db", directory / "test.log", strategies=directory
                )
            ) as client:
                observed = client.get("/totals").raise_for_status().json()[tool]
            tests = [
                (report["rows"], report["expected"]),
                ([["a", 5, "pending"]], 0),
                ([["a", 3, "paid"], ["b", 3, "paid"]], 6),
            ]
            if s["decision"]["tool"] == "report":
                tests.append(([["a", 5, "paid"], ["a", -5, "reversed"]], 0))
            actual = [total(rows, mode.read_text()) for rows, _ in tests]
            passed = observed == report["expected"] and actual == [
                expected for _, expected in tests
            ]
            results.append(
                {
                    "strategy": candidate,
                    "api_total": observed,
                    "observed": actual,
                    "expected": [x for _, x in tests],
                    "passed": passed,
                }
            )
            event("patch_validation", status="pass" if passed else "rollback")
            if passed:
                break
    s["validation"] = results
    s["tested_ref"] = ref
    s["handoff"] = (
        "Local strategy diff ready for engineering review"
        if passed
        else "Rolled back. Check reversal semantics and duplicate IDs before changing aggregation."
    )
    save(db, s, "review" if passed else "escalated", actor)
    return s
