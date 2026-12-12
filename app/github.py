"""Explicitly approved publication to a dedicated sandbox only."""

import base64
import re

import httpx

from app.agent import stamp
from app.events import event

SANDBOX = "Chandrakant-Suman/IntelliResolve-Sandbox"
SANDBOX_ID = 1494332219
BASELINE = "6eda4ba46bb7e5a51b4075519fd8f4ac2d630a83"  # pragma: allowlist secret - public sandbox commit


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
    if kind == "issue" and s.get("version") == ref and s["status"] == "in progress":
        ticket = db.find("tickets", key=ref, parent=s["id"])[0]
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
        and s["decision"]["tool"] == "collections"
    ):
        title = "Deduplicate paid collections by transaction ID"
        evidence = db.find("evidence", key=ref, parent=s["id"])[0]
        if (
            evidence.get("repository") != SANDBOX
            or evidence.get("fixture_revision") != BASELINE
        ):
            raise ValueError("Repeat investigation against current sandbox")
        body = f"Synthetic reproduction returned {evidence['actual']} instead of {evidence['expected']}. Unique aggregation passed the local fixture checks. Review the strategy change before merging."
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
            path = "contents/sandbox/collections.mode"
            original = client.get(path, params={"ref": head}).raise_for_status().json()
            if base64.b64decode(original["content"]).strip() != b"paid":
                raise ValueError("Sandbox source changed")
        db.put("approvals", action_id, record, s["id"])
        db.audit(actor, "authorize " + kind, ref, "approved", approval=action_id)
        event("sandbox_publication_started", tool=kind, workflow_id=s["id"])
        payload = {"title": marker + " " + title, "body": body}
        if kind == "issue":
            response = client.post("issues", json=payload)
        else:
            branch = "fix/collections-" + ref
            client.post(
                "git/refs", json={"ref": "refs/heads/" + branch, "sha": head}
            ).raise_for_status()
            client.put(
                path,
                json={
                    "message": "fix: aggregate unique paid transactions",
                    "content": base64.b64encode(b"unique\n").decode(),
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
