from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.security import Login, create_user


def test_permissions(tmp_path):
    cfg = Settings(
        _env_file=None,
        sqlite_path=tmp_path / "test.db",
        app_env="test",
        sandbox_mode="fixture",
    )
    with TestClient(create_app(cfg)) as c:
        assert c.get("/workspace").status_code == 401

        def sign(name, role):
            data = {"name": name, "password": name * 12}
            create_user(c.app.state.store, Login(**data), role)
            token = c.post("/login", json=data).json()["token"]
            c.headers["Authorization"] = "Bearer " + token

        sign("alice", "requester")
        s = c.post(
            "/action",
            json={
                "action": "message",
                "text": "dashboard incorrect 250 instead of 150",
            },
        ).json()
        test = {"action": "test", "case": s["id"], "ref": s["evidence"][0]}
        assert c.post("/action", json=test).status_code == 403
        sign("other", "requester")
        assert c.get("/cases/" + s["id"]).status_code == 403
        sign("reviewer", "approver")
        assert c.post("/action", json=test).json()["validation"][0]["passed"]
        assert c.post("/action", json=test).status_code == 409
        c.post("/logout")
        assert c.get("/workspace").status_code == 401


def test_free_text_requirements_over_api(tmp_path):
    cfg = Settings(_env_file=None, sqlite_path=tmp_path / "t.db", app_env="test")
    with TestClient(create_app(cfg)) as c:

        def sign(name, role):
            data = {"name": name, "password": name * 12}
            create_user(c.app.state.store, Login(**data), role)
            c.headers["Authorization"] = (
                "Bearer " + c.post("/login", json=data).json()["token"]
            )

        sign("rita", "requester")
        s = c.post(
            "/action",
            json={"action": "message", "text": "Managers want a weekly export"},
        ).json()
        s = c.post(
            "/action",
            json={
                "action": "message",
                "case": s["id"],
                "text": "Managers currently copy 40 rows by hand each Monday.",
            },
        ).json()
        assert s["status"] == "draft" and s["missing"] == ["Objectives"]
        s = c.post(
            "/action",
            json={
                "action": "message",
                "case": s["id"],
                "text": "The goal is to save each manager an hour every week.",
            },
        ).json()
        assert s["status"] == "pending"
        sign("pat", "pm")
        body = {
            "action": "statement",
            "case": s["id"],
            "ref": s["version"],
            "text": "The export must include pending rows.",
        }
        s = c.post("/action", json=body).json()
        sign("lee", "approver")
        body.update(ref=s["version"], text="The export must exclude pending rows.")
        s = c.post("/action", json=body).json()
        assert s["status"] == "conflict"
        # Stale revisions are refused rather than silently merged.
        assert c.post("/action", json={**body, "ref": "old"}).status_code == 409
        sign("eve", "engineer")
        resolve = {
            "action": "resolve",
            "case": s["id"],
            "ref": s["version"],
            "text": "Exclude pending rows; show them in a separate tab.",
        }
        assert c.post("/action", json=resolve).status_code == 403
        sign("pat2", "pm")
        assert c.post("/action", json=resolve).json()["status"] == "pending"
        doc = c.get("/cases/" + s["id"]).json()["documents"][-1]
        assert "Resolved decisions" in doc and "separate tab" in doc
