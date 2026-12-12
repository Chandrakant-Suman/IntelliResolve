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
