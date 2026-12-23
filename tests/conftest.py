import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """TestClient backed by an isolated, empty temporary SQLite file.

    TASKS_DB_PATH is set before the client starts so the startup init_db()
    and every per-request connection use the temporary file, never tasks.db.
    """
    monkeypatch.setenv("TASKS_DB_PATH", str(tmp_path / "test.db"))
    with TestClient(app) as test_client:
        yield test_client
