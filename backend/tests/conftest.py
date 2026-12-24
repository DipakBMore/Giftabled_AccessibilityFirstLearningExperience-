import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_tmp = tempfile.mkdtemp(prefix="learnable_api_test_")
os.environ["DATABASE_URL"] = "sqlite:///" + Path(_tmp, "test.db").as_posix()
os.environ["CHROMA_PERSIST_DIR"] = str(Path(_tmp, "chroma"))
os.environ["FILE_STORAGE_DIR"] = str(Path(_tmp, "uploads"))

from backend.app.main import app  # noqa: E402


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def register(client: TestClient, email: str | None = None):
    import uuid

    email = email or f"user{uuid.uuid4().hex[:10]}@example.com"
    r = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert r.status_code == 200, r.text
    return r.json()["token"], email
