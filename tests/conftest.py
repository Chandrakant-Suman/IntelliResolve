"""Keep ordinary tests independent of a developer's provider and database settings."""

import pytest

from app.config import Settings


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    monkeypatch.setitem(Settings.model_config, "env_file", None)
