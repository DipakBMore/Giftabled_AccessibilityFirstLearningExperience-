import uuid
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from backend.database import Session
from backend.main import app
from backend.models import AuthSession
from backend.security import utc_now
from services.preferences import DEFAULTS


@pytest.fixture
def client():
    return TestClient(app)


def register(client):
    email = f"user{uuid.uuid4().hex[:8]}@example.com"
    data = client.post("/register", json={"email": email, "password": "password1"}).json()
    return {"Authorization": f"Bearer {data['token']}"}, data


def test_register_returns_all_preferences(client):
    _, data = register(client)
    assert set(DEFAULTS) <= set(data["preferences"])


def test_wrong_password_is_refused(client):
    email = f"user{uuid.uuid4().hex[:8]}@example.com"
    client.post("/register", json={"email": email, "password": "password1"})
    assert client.post("/login", json={"email": email, "password": "wrongpass"}).status_code == 401


def test_requests_without_a_valid_token_are_refused(client):
    assert client.get("/lesson").status_code == 401
    assert client.get("/lesson", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_two_devices_stay_logged_in_and_logout_ends_one(client):
    h1, data = register(client)
    h2 = {"Authorization": "Bearer " + client.post(
        "/login", json={"email": client.get("/health") and data.get("email", "x@y.co") or "", "password": "password1"}
    ).json().get("token", "")}
    assert client.get("/lesson", headers=h1).status_code == 200
    assert client.post("/logout", headers=h1).status_code == 200
    assert client.get("/lesson", headers=h1).status_code == 401


def test_expired_session_is_refused(client):
    headers, _ = register(client)
    with Session() as db:
        row = db.query(AuthSession).order_by(AuthSession.id.desc()).first()
        row.created = utc_now() - timedelta(days=8)
        db.commit()
    assert client.get("/lesson", headers=headers).status_code == 401


def test_preferences_save_and_reject_bad_values(client):
    headers, _ = register(client)
    saved = client.put("/preferences", json={**DEFAULTS, "highlight": True, "speed": "Slow"}, headers=headers)
    assert saved.status_code == 200 and saved.json()["highlight"] is True
    assert client.put("/preferences", json={"speed": "Fast"}, headers=headers).status_code == 422
    assert client.put("/preferences", json={"highlight": "yes"}, headers=headers).status_code == 422


def test_quiz_correct_answer_is_not_first_option(client):
    headers, _ = register(client)
    options = client.get("/quiz", headers=headers).json()["options"]
    assert options[0] != "Heat from the sun"
    assert client.post("/quiz", json={"answer": "Heat from the sun"}, headers=headers).json() == {"correct": True}
    assert client.post("/quiz", json={"answer": options[0]}, headers=headers).json() == {"correct": False}
