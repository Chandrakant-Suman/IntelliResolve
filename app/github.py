"""Explicitly approved publication to a dedicated sandbox only."""

import base64

import httpx

from app.agent import stamp


def target(cfg):
    repo = cfg.github_sandbox_repo
    if not (
        cfg.github_token
        and cfg.github_owner
        and repo
        and repo.lower().endswith("-sandbox")
    ):
        return ""
    return f"{cfg.github_owner}/{repo}"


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
        "Authorization": "Bearer " + cfg.github_token.get_secret_value(),
        "Accept": "application/vnd.github+json",
    }
    with httpx.Client(
        base_url=f"https://api.github.com/repos/{repo}/",
        headers=headers,
        transport=transport,
        timeout=cfg.tool_timeout,
    ) as client:
        meta = client.get(str(client.base_url).rstrip("/")).raise_for_status().json()
        if (
            meta["full_name"].lower() != repo.lower()
            or meta["default_branch"] != "main"
        ):
            raise PermissionError()
        db.put("approvals", action_id, record, s["id"])
        db.audit(actor, "authorize " + kind, ref, "approved", approval=action_id)
        payload = {"title": marker + " " + title, "body": body}
        if kind == "issue":
            response = client.post("issues", json=payload)
        else:
            head = (
                client.get("git/ref/heads/main")
                .raise_for_status()
                .json()["object"]["sha"]
            )
            path = "contents/sandbox/collections.mode"
            original = client.get(path, params={"ref": head}).raise_for_status().json()
            if base64.b64decode(original["content"]).strip() != b"paid":
                raise ValueError("Sandbox source changed")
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
        return record
