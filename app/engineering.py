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
from app.knowledge import retrieve
from app.repair import (
    FUNCTIONS,
    cases,
    execute,
    function_source,
    next_candidate,
    patched_file,
)
from sandbox.service import dispatch, service

TOOLS = {"collections", "report", "dialer", "whatsapp"}
RULE_QUERY = "ledger total rule reversed reversal refund pending paid transaction"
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
        source = {"dialer": service, "whatsapp": dispatch}.get(tool, service)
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
                # Independent oracle: each paid transaction counted once.
                expected = dbfile.execute(
                    "SELECT SUM(amount) FROM (SELECT DISTINCT tx,amount FROM ledger WHERE status='paid')"
                ).fetchone()[0]
            name = FUNCTIONS[tool]
            evidence.update(
                rows=rows,
                expected=expected,
                actual=result[tool],
                function=name,
                source=function_source(name),
            )
            if expected != result[tool]:
                evidence["finding"] = (
                    f"{name} returns {result[tool]} but the distinct paid ledger "
                    f"total is {expected}"
                )
                knowledge = retrieve(db, state["owner"], RULE_QUERY)
                candidate, reason = next_candidate(
                    cfg, db, tool, evidence, [], knowledge
                )
                if candidate:
                    evidence["proposal"] = candidate
                    evidence["diffs"] = [candidate["diff"]]
                    target = "awaiting approval"
                else:
                    evidence["escalation"] = reason
                    target = "escalated"
    ref = uuid4().hex
    db.put("evidence", ref, evidence, state["id"])
    state["evidence"].append(ref)
    save(db, state, target, "agent")
    return state


def validate_patch(db, s, actor, ref, cfg=None):
    """Run approved, generated candidates in isolation with bounded recovery."""
    from app.config import Settings

    cfg = cfg or Settings()
    if s["status"] != "awaiting approval" or s["evidence"][-1] != ref:
        raise ValueError("Stale patch")
    report = db.find("evidence", key=ref, parent=s["id"])[0]
    limit = cfg.max_patch_attempts
    db.put(
        "approvals",
        ref,
        {
            "actor": actor,
            "action": f"test up to {limit} generated candidates in an isolated process",
            "ref": ref,
            "first_candidate": report["proposal"]["diff"],
        },
        s["id"],
    )
    tool = s["decision"]["tool"]
    trusted = cases(FUNCTIONS[tool], report)
    knowledge = retrieve(db, s["owner"], RULE_QUERY)
    attempts, candidate, reason = [], report["proposal"], ""
    while candidate and len(attempts) < limit:
        outcome = (
            {"passed": False, "reason": candidate["check"], "results": []}
            if candidate["check"]
            else execute(
                candidate["source"], candidate["function"], trusted, cfg.tool_timeout
            )
        )
        attempts.append({**candidate, **outcome})
        event(
            "patch_validation",
            status="pass" if outcome["passed"] else "rollback",
            attempt=len(attempts),
            workflow_id=s["id"],
        )
        if outcome["passed"]:
            break
        if len(attempts) >= limit:
            reason = f"Attempt limit of {limit} reached."
            break
        candidate, reason = next_candidate(cfg, db, tool, report, attempts, knowledge)
    passed = bool(attempts) and attempts[-1]["passed"]
    s["validation"] = [
        {
            k: a[k]
            for k in (
                "attempt",
                "generator",
                "hypothesis",
                "diff",
                "passed",
                "reason",
                "results",
            )
        }
        for a in attempts
    ]
    s["tested_ref"] = ref
    if passed:
        winner = attempts[-1]
        s["patch"] = {
            "function": winner["function"],
            "hypothesis": winner["hypothesis"],
            "file": patched_file(winner["function"], winner["source"]),
        }
        s["handoff"] = (
            f"Attempt {winner['attempt']} passed every trusted case. The original "
            "source is unchanged; the diff is ready for engineering review."
        )
    else:
        s.pop("patch", None)
        s["handoff"] = (
            "Escalated to engineering. Every candidate was discarded and the source is unchanged."
        )
        s["escalation"] = {
            "problem": s["original"],
            "expected": report["expected"],
            "actual": report["actual"],
            "evidence": ref,
            "hypotheses": [a["hypothesis"] for a in attempts],
            "attempts": len(attempts),
            "failures": [r for a in attempts for r in a["results"] if not r["passed"]][
                :6
            ],
            "next_step": reason or "Review the failing cases and the business rule.",
        }
    save(db, s, "review" if passed else "escalated", actor)
    return s
