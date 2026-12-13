"""End-to-end permission matrix for every role, enforced by the API."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.security import Login, create_user

ROLES = ["requester", "pm", "engineer", "approver", "admin"]


def client(tmp_path):
    cfg = Settings(
        _env_file=None,
        sqlite_path=tmp_path / "roles.db",
        app_env="test",
        sandbox_mode="fixture",
    )
    c = TestClient(create_app(cfg))
    c.__enter__()
    tokens = {}
    for name in ["owner", "other", *ROLES]:
        role = "requester" if name in ("owner", "other") else name
        data = {"name": name + "x", "password": (name + "x") * 12}
        create_user(c.app.state.store, Login(**data), role)
        tokens[name] = c.post("/login", json=data).json()["token"]

    def call(who, body):
        return c.post(
            "/action", json=body, headers={"Authorization": "Bearer " + tokens[who]}
        )

    def get(who, path):
        return c.get(path, headers={"Authorization": "Bearer " + tokens[who]})

    return c, call, get


def test_every_role_can_submit_and_sees_the_right_cases(tmp_path):
    c, call, get = client(tmp_path)
    for who in ["owner", *ROLES]:
        r = call(who, {"action": "message", "text": "Something is broken"})
        assert r.status_code == 200, who
    case = get("owner", "/workspace").json()["cases"][0]["id"]
    # Requesters see only their own requests; staff see all of them.
    assert len(get("owner", "/workspace").json()["cases"]) == 1
    assert get("other", "/cases/" + case).status_code == 403
    for staff in ["pm", "engineer", "approver", "admin"]:
        assert get(staff, "/cases/" + case).status_code == 200, staff
    # Only admins see the audit trail.
    assert "audit" in get("admin", "/cases/" + case).json()
    assert "audit" not in get("pm", "/cases/" + case).json()
    c.__exit__(None, None, None)


def test_fix_testing_needs_an_approver_who_is_not_the_requester(tmp_path):
    c, call, _get = client(tmp_path)
    s = call(
        "owner",
        {"action": "message", "text": "Collection dashboard shows 250 not 150"},
    ).json()
    test = {"action": "test", "case": s["id"], "ref": s["evidence"][-1]}
    for who in ["owner", "other", "pm", "engineer"]:
        assert call(who, test).status_code == 403, who
    assert call("approver", test).json()["status"] == "review"
    c.__exit__(None, None, None)


def test_requirements_roles(tmp_path):
    c, call, _get = client(tmp_path)
    s = call(
        "owner", {"action": "message", "text": "Managers want a weekly export"}
    ).json()
    for text in [
        "Managers currently copy 40 rows by hand each Monday.",
        "The goal is to save each manager an hour every week.",
    ]:
        s = call("owner", {"action": "message", "case": s["id"], "text": text}).json()
    assert s["status"] == "pending"

    def say(who, text, action="statement"):
        nonlocal s
        r = call(
            who, {"action": action, "case": s["id"], "ref": s["version"], "text": text}
        )
        if r.status_code == 200:
            s = r.json()
        return r.status_code

    # Every staff role and the requester may add free-text input.
    assert say("engineer", "Depends on the existing reporting API.") == 200
    assert say("pm", "The export must include pending rows.") == 200
    assert say("approver", "The export must exclude pending rows.") == 200
    assert s["status"] == "conflict"
    resolution = "Exclude pending rows and list them on a second sheet."
    for who in ["owner", "engineer"]:
        assert say(who, resolution, "resolve") == 403, who
    assert say("pm", resolution, "resolve") == 200 and s["status"] == "pending"
    approve = {"action": "approve", "case": s["id"], "ref": s["version"], "text": "ok"}
    for who in ["owner", "other", "pm", "engineer"]:
        assert call(who, approve).status_code == 403, who
    assert call("approver", approve).json()["status"] == "in progress"
    c.__exit__(None, None, None)


def test_delivery_follow_up_and_admin_only_actions(tmp_path):
    c, call, _get = client(tmp_path)
    s = call("owner", {"action": "message", "text": "Something is broken"}).json()
    s = call("owner", {"action": "message", "case": s["id"], "text": "unsure"}).json()
    assert s["status"] == "escalated"
    deliver = {"action": "deliver", "case": s["id"], "text": "Fixed in build 12"}
    for who in ["owner", "pm", "approver"]:
        assert call(who, deliver).status_code == 403, who
    assert call("engineer", deliver).json()["status"] == "validation"
    reopen = {"action": "reopen", "case": s["id"], "text": "Still wrong on Monday"}
    assert call("other", reopen).status_code == 403
    assert call("owner", reopen).json()["status"] == "reopened"
    knowledge = {"action": "publish", "field": "Rule", "text": "Synthetic rule"}
    for who in ["owner", "pm", "engineer", "approver"]:
        assert call(who, knowledge).status_code == 403, who
    assert call("admin", knowledge).json() == {"status": "saved"}
    for who in ["owner", "approver"]:
        assert call(who, {"action": "sync"}).status_code == 403, who
    for who in ["pm", "engineer", "admin"]:
        assert call(who, {"action": "sync"}).status_code == 200, who
    c.__exit__(None, None, None)
