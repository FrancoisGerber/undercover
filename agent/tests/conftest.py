import pytest
from fastapi.testclient import TestClient

from agent import tools
from backend import store
from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "agent.db")
    monkeypatch.setattr(store, "_READY", set())
    monkeypatch.setattr(tools, "backend", lambda: TestClient(app))
    return TestClient(app)
