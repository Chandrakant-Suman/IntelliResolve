import socket
import threading
import time
from secrets import token_urlsafe

import uvicorn
from streamlit.testing.v1 import AppTest

from app.config import Settings
from app.main import create_app
from app.security import Login, create_user


def test_workspace(tmp_path, monkeypatch):
    cfg = Settings(
        _env_file=None,
        sqlite_path=tmp_path / "db",
        app_env="test",
        sandbox_mode="fixture",
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        monkeypatch.setenv("API_URL", f"http://127.0.0.1:{port}")
        api = create_app(cfg)
        server = uvicorn.Server(uvicorn.Config(api, log_level="error", ws="none"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            value = token_urlsafe(18)
            create_user(
                api.state.store, Login(name="tester", password=value), "requester"
            )
            ui = AppTest.from_file(
                "../frontend/streamlit_app.py", default_timeout=30
            ).run()
            ui.text_input[0].input("tester")
            ui.text_input[1].input(value)
            ui.button[0].click().run()
            assert not ui.exception and not ui.error
            ui.chat_input[0].set_value(
                "The collection dashboard is showing incorrect numbers."
            ).run()
            assert not ui.exception and not ui.error
            assert len(ui.chat_message) == 2
            ui.chat_input[0].set_value("250 instead of 150").run()
            assert not ui.exception and not ui.error
            assert api.state.store.find("workflows")[0]["status"] == "awaiting approval"
            # A free-form product request produces a rendered PRD and a text box.
            new = next(b for b in ui.button if b.label == "New request")
            new.click().run()
            ui.chat_input[0].set_value("We need AI to improve agent productivity").run()
            ui.chat_input[0].set_value(
                "Agents currently spend 10 minutes on notes. Target 5 minutes."
            ).run()
            assert not ui.exception and not ui.error
            rendered = " ".join(m.value for m in ui.markdown)
            assert "Product requirements" in rendered and "agent proposal" in rendered
            labels = [b.label for b in ui.button]
            assert "Add to requirements" in labels
            assert not any(s.label == "Requirement field" for s in ui.selectbox)
        finally:
            server.should_exit = True
            thread.join(5)
