import uuid

from fastapi.testclient import TestClient

from backend.main import app
from services.preferences import DEFAULTS


def test_register_login_and_preferences():
    with TestClient(app) as client:
        email = f"user{uuid.uuid4().hex[:8]}@example.com"
        r = client.post("/api/v1/auth/register", json={"email": email, "password": "password1"})
        assert r.status_code == 200
        headers = {"Authorization": "Bearer " + r.json()["token"]}
        features = client.get("/api/v1/accessibility/features").json()
        assert {f["feature_name"] for f in features} == set(DEFAULTS)
        assert client.get("/api/v1/accessibility/preferences", headers=headers).json() == DEFAULTS
        saved = client.put("/api/v1/accessibility/preferences", json={"highlight": True}, headers=headers)
        assert saved.status_code == 200 and saved.json()["highlight"] is True
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "wrongpass"}).status_code == 401
        assert client.get("/api/v1/notebooks").status_code == 401
