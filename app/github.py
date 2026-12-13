"""Explicitly approved publication to a dedicated sandbox only."""

import base64
import re

import httpx

from app.agent import stamp
from app.events import event
from app.repair import FUNCTIONS, LEDGER

SANDBOX = "Chandrakant-Suman/IntelliResolve-Sandbox"
SANDBOX_ID = 1494332219
BASELINE = "0a89a6a697c67ce54566861cdb93305655d6cee1"  # pragma: allowlist secret - public sandbox commit


def target(cfg):
    if (
        not cfg.sandbox_github_token
        or f"{cfg.github_owner}/{cfg.github_sandbox_repo}" != SANDBOX
    ):
        return ""
    return SANDBOX


def sync_publications(db, cfg, transport=None):
    """Refresh sandbox metadata without closing a request on the user's behalf."""
    if not target(cfg):
        return 0
    links = []
    for record in db.find("approvals"):
        if record.get("target") != SANDBOX or not record.get("url"):
            continue
        match = re.fullmatch(
            rf"https://github.com/{re.escape(SANDBOX)}/(pull|issues)/([1-9][0-9]*)",
            record["url"],
        )
        if match:
            links.append((record, *match.groups()))
    if not links:
        return 0
    headers = {"Authorization": "Bearer " + cfg.sandbox_github_token.get_secret_value()}
    completed = 0
    with httpx.Client(
        base_url=f"https://api.github.com/repos/{SANDBOX}/",
        headers=headers,
        timeout=cfg.tool_timeout,
        transport=transport,
        follow_redirects=False,
    ) as client:
        for record, kind, number in links:
            try:
                path = "pulls" if kind == "pull" else "issues"
                response = client.get(f"{path}/{number}").raise_for_status().json()
                if response["html_url"] != record["url"] or response["state"] not in (
                    "open",
                    "closed",
                ):
                    raise ValueError("Unexpected remote metadata")
                state = "merged" if response.get("merged") else response["state"]
                previous = db.find("remote", key=record["url"])
                before = previous[0]["state"] if previous else None
                db.put(
                    "remote",
                    record["url"],
                    {
                        "url": record["url"],
                        "state": state,
                        "draft": bool(response.get("draft")),
                        "checked": stamp(),
                    },
                    record["ref"],
                    replace=True,
                )
                if state != before:
                    db.audit(
                        "agent",
                        "sync " + kind,
                        record["ref"],
                        "observed",
                        before=before,
                        after=state,
                    )
                completed += 1
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                event("sandbox_sync_failed", tool=kind)
                db.audit("agent", "sync " + kind, record["ref"], "remote failure")
    return completed


def publish_review(db, cfg, s, actor, kind, ref, transport=None):
    repo = target(cfg)
    if not repo or actor == s["owner"]:
        raise PermissionError()
    tickets = db.find("tickets", key=ref, parent=s["id"]) if kind == "issue" else []
    if (
        tickets
        and tickets[0].get("prd", ref) == s.get("version")
        and tickets[0]["status"] == "open"
        and s["status"] == "in progress"
    ):
        ticket = tickets[0]
        title = ticket["title"][:120]
        body = "\n\n".join(
            ticket[k] for k in ("story", "criteria", "measure", "dependencies", "done")
        )
    elif (
        kind == "pull"
        and s.get("tested_ref") == ref
        and s["evidence"][-1] == ref
        and s["status"] == "review"
        and s["validation"][-1]["passed"]
        and s["decision"]["tool"] in FUNCTIONS
        and s.get("patch")
    ):
        title = f"Fix {s['patch']['function']}: {s['patch']['hypothesis']}"[:120]
        evidence = db.find("evidence", key=ref, parent=s["id"])[0]
        if (
            evidence.get("repository") != SANDBOX
            or evidence.get("fixture_revision") != BASELINE
        ):
            raise ValueError("Repeat investigation against current sandbox")
        attempts = "\n".join(
            f"- Attempt {a['attempt']} ({a['generator']}): {a['hypothesis']} -> {a['reason']}"
            for a in s["validation"]
        )
        body = (
            f"Synthetic reproduction returned {evidence['actual']} instead of "
            f"{evidence['expected']}. IntelliResolve generated this change, an approver "
            "authorized isolated testing, and it passed every trusted case in "
            f"sandbox/acceptance.json.\n\n{attempts}\n\nDraft for human review. Read "
            "the diff and sandbox CI before deciding whether to merge."
        )
    else:
        raise ValueError("Nothing eligible for publication")
    marker = f"[IntelliResolve {ref}]"
    action_id = f"{repo}/{kind}/{ref}"
    previous = db.find("approvals", key=action_id)
    if previous:
        if previous[0].get("url"):
            return previous[0]
        raise ValueError("Publication already attempted. Reconcile with the remote.")
    record = {"actor": actor, "target": repo, "ref": ref, "kind": kind, "at": stamp()}
    headers = {
        "Authorization": "Bearer " + cfg.sandbox_github_token.get_secret_value(),
        "Accept": "application/vnd.github+json",
    }
    with httpx.Client(
        base_url=f"https://api.github.com/repos/{repo}/",
        headers=headers,
        transport=transport,
        follow_redirects=False,
        timeout=cfg.tool_timeout,
    ) as client:
        meta = client.get(str(client.base_url).rstrip("/")).raise_for_status().json()
        if (
            meta["full_name"] != SANDBOX
            or meta["id"] != SANDBOX_ID
            or meta["default_branch"] != "main"
        ):
            raise PermissionError()
        if kind == "pull":
            head = (
                client.get("git/ref/heads/main")
                .raise_for_status()
                .json()["object"]["sha"]
            )
            if head != BASELINE:
                event("sandbox_revision_changed", workflow_id=s["id"])
                raise ValueError("Review and retest the new sandbox revision first")
            record["base_sha"] = head
            path = "contents/sandbox/ledger.py"
            original = client.get(path, params={"ref": head}).raise_for_status().json()
            remote = base64.b64decode(original["content"]).decode()
            local = LEDGER.read_text(encoding="utf8")
            if remote.replace("\r\n", "\n") != local.replace("\r\n", "\n"):
                raise ValueError("Sandbox source changed")
        db.put("approvals", action_id, record, s["id"])
        db.audit(actor, "authorize " + kind, ref, "approved", approval=action_id)
        event("sandbox_publication_started", tool=kind, workflow_id=s["id"])
        payload = {"title": marker + " " + title, "body": body}
        if kind == "issue":
            response = client.post("issues", json=payload)
        else:
            branch = f"fix/{s['decision']['tool']}-{ref}"
            client.post(
                "git/refs", json={"ref": "refs/heads/" + branch, "sha": head}
            ).raise_for_status()
            client.put(
                path,
                json={
                    "message": "fix: " + s["patch"]["hypothesis"][:60].lower(),
                    "content": base64.b64encode(s["patch"]["file"].encode()).decode(),
                    "sha": original["sha"],
                    "branch": branch,
                },
            ).raise_for_status()
            response = client.post(
                "pulls", json={**payload, "base": "main", "head": branch, "draft": True}
            )
        record["url"] = response.raise_for_status().json()["html_url"]
        db.put("approvals", action_id, record, s["id"], replace=True)
        db.audit(actor, "publish " + kind, ref, "published", approval=action_id)
        event("sandbox_publication_completed", tool=kind, workflow_id=s["id"])
        return record
