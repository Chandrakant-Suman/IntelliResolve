import logging
from secrets import token_urlsafe
from threading import RLock
from time import monotonic

import httpx
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from app.agent import turn
from app.engineering import inspect_case, validate_patch
from app.events import event
from app.github import publish_review, sync_publications, target
from app.knowledge import publish
from app.ownership import follow, reminders
from app.product import PRODUCT_STATES, approve, compose, markdown
from app.security import Login, hasher

router = APIRouter()
lock = RLock()
permissions = {
    "issue": set(),
    "pull": set(),
    "statement": {"pm", "approver", "requester", "engineer"},
    "resolve": {"pm", "approver"},
    "approve": {"approver"},
    "reject": {"approver"},
    "test": {"approver"},
    "deliver": {"engineer"},
    "block": {"engineer", "pm"},
    "resume": {"engineer", "pm"},
    "confirm": {"requester"},
    "reopen": {"requester"},
    "publish": set(),
    "sync": {"pm", "engineer"},
}


class Action(BaseModel, extra="forbid"):
    action: str = Field(max_length=24)
    case: str = Field(default="", max_length=32)
    text: str = Field(default="", max_length=2000)
    field: str = Field(default="", max_length=100)
    ref: str = Field(default="", max_length=100)


# Failed sign-ins per account and per client address within a sliding window.
WINDOW, ACCOUNT_LIMIT, CLIENT_LIMIT = 900, 5, 20


def throttled(failures: dict, keys: tuple[str, str], now: float) -> bool:
    if len(failures) > 5000:  # bound memory when many unknown names are tried
        for key in [k for k, v in failures.items() if not v or now - v[-1] >= WINDOW]:
            del failures[key]
    for key, limit in zip(keys, (ACCOUNT_LIMIT, CLIENT_LIMIT), strict=True):
        recent = [t for t in failures.get(key, []) if now - t < WINDOW]
        failures[key] = recent
        if len(recent) >= limit:
            return True
    return False


@router.post("/login")
def login(request: Request, data: Login):
    state = request.app.state
    now = monotonic()
    keys = ("account:" + data.name, "client:" + getattr(request.client, "host", ""))
    with lock:
        if throttled(state.failures, keys, now):
            event("login", logging.WARNING, status="throttled")
            state.store.audit(data.name, "login", "session", "throttled")
            raise HTTPException(
                429,
                "Too many failed attempts. Try again later.",
                {"Retry-After": "900"},
            )
    users = state.store.find("users", key=data.name)
    try:
        if not users or not hasher.verify(
            users[0]["hash"], data.password.get_secret_value()
        ):
            raise VerifyMismatchError()
    except VerifyMismatchError as exc:
        with lock:
            for key in keys:
                state.failures.setdefault(key, []).append(now)
        event("login", logging.WARNING, status="rejected")
        state.store.audit(data.name, "login", "session", "rejected")
        raise HTTPException(401, "Invalid login") from exc
    state.failures.pop(keys[0], None)
    event("login", status="ok")
    token = token_urlsafe(32)
    state.sessions[token] = (data.name, monotonic() + 3600)
    state.store.audit(data.name, "login", "session", "ok")
    return {"token": token}


def identity(request: Request, authorization: str = Header("")):
    state = request.app.state
    token = authorization.removeprefix("Bearer ")
    name, expiry = state.sessions.get(token, ("", 0))
    if expiry <= monotonic():
        state.sessions.pop(token, None)
        raise HTTPException(401, "Sign in again")
    user = state.store.find("users", key=name)[0]
    return name, user["role"], token


auth = Depends(identity)


@router.post("/logout")
def logout(request: Request, user=auth):
    request.app.state.sessions.pop(user[2], None)
    return {"status": "signed out"}


def visible(db, case, name, role):
    rows = db.find("workflows", key=case)
    if not rows or role == "requester" and rows[0]["owner"] != name:
        raise HTTPException(403, "No access")
    return rows[0]


@router.get("/workspace")
def workspace(request: Request, user=auth):
    db = request.app.state.store
    name, role, _ = user
    cases = db.find("workflows", parent=name if role == "requester" else None)
    return {
        "name": name,
        "role": role,
        "cases": cases,
        "knowledge": db.find("knowledge", parent="shared"),
        "sandbox": request.app.state.cfg.sandbox_mode,
        "destination": target(request.app.state.cfg) if role == "admin" else "",
    }


@router.get("/cases/{case}")
def detail(request: Request, case: str, user=auth):
    db = request.app.state.store
    visible(db, case, *user[:2])
    data = {
        kind: db.find(kind, parent=case)
        for kind in (
            "messages",
            "evidence",
            "prds",
            "tickets",
            "tasks",
            "feedback",
            "approvals",
        )
    }
    data["documents"] = [markdown(d) for d in data["prds"]]
    data["remote"] = [
        remote
        for item in data["approvals"]
        if item.get("url")
        for remote in db.find("remote", key=item["url"])
    ]
    if user[1] == "admin":
        data["audit"] = db.find("audit", parent=case)
    return data


@router.post("/action")
def execute(request: Request, command: Action, user=auth):
    db = request.app.state.store
    cfg = request.app.state.cfg
    name, role, _ = user
    a = command.action
    with lock:
        try:
            if a == "message":
                if command.case:
                    s = visible(db, command.case, name, role)
                    if s["owner"] != name or s["status"] not in {
                        "gathering",
                        "review",
                        "deferred",
                        "escalated",
                        "discovery",
                        "reopened",
                        "classified",
                        *PRODUCT_STATES,
                    }:
                        raise PermissionError()
                return turn(db, cfg, name, command.text, command.case, inspect_case)
            if a not in permissions:
                raise ValueError()
            if (
                a == "publish"
                and role == "admin"
                and command.field.strip()
                and command.text.strip()
            ):
                publish(db, command.field, command.text)
                db.audit(name, "publish", "knowledge", "ok")
                return {"status": "saved"}
            if a == "sync" and role in {"admin", "pm", "engineer"}:
                reminders(db)
                return {"status": "synced", "publications": sync_publications(db, cfg)}
            s = visible(db, command.case, name, role)
            if (
                role != "admin"
                and role not in permissions[a]
                and not (a in {"confirm", "reopen"} and s["owner"] == name)
            ):
                raise PermissionError()
            if a == "test":
                if cfg.sandbox_mode != "fixture" or name == s["owner"]:
                    raise PermissionError()
                return validate_patch(db, s, name, command.ref, cfg)
            if a in {"pull", "issue"}:
                if command.field != target(cfg):
                    raise PermissionError()
                try:
                    return publish_review(db, cfg, s, name, a, command.ref)
                except (httpx.HTTPError, KeyError) as exc:
                    db.audit(name, a, s["id"], "remote failure")
                    raise HTTPException(
                        502,
                        "Check the sandbox repository for partial publication before retrying",
                    ) from exc
            if a in {"statement", "resolve"}:
                if (
                    s.get("version", "") != command.ref
                    or s["status"] not in PRODUCT_STATES
                    or s["decision"]["category"] not in {"feature", "enhancement"}
                ):
                    raise ValueError()
                return compose(
                    db, s, cfg, name, command.text, resolution=a == "resolve"
                )
            if a in {"approve", "reject"}:
                return approve(db, s, name, command.ref, command.text, a == "approve")
            if a in {"deliver", "block", "resume", "confirm", "reopen"}:
                if a == "deliver" and name == s["owner"]:
                    raise PermissionError()
                return follow(db, s, name, a, command.text)
            raise PermissionError()
        except PermissionError as exc:
            db.audit(name, a, command.case, "denied")
            raise HTTPException(
                403, "Role or ownership does not permit this action"
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                409, "Check input, current state and revision. Refresh before retrying."
            ) from exc
