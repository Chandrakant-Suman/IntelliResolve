"""Keep ordinary tests independent of a developer's provider and database settings."""

import sys

import pytest

from app.config import Settings


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    # The optional encoder is exercised separately with a local model cache.
    monkeypatch.setitem(sys.modules, "faiss", None)
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    monkeypatch.setitem(Settings.model_config, "env_file", None)
