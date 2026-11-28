import pytest
from fastapi.testclient import TestClient

from backend import store
from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "undercover.db")
    monkeypatch.setattr(store, "_READY", set())
    return TestClient(app)
