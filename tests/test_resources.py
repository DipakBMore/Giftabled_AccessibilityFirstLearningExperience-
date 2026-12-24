import uuid

import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture
def client():
    return TestClient(app)


def login_headers(client):
    email = f"user{uuid.uuid4().hex[:8]}@example.com"
    data = client.post("/register", json={"email": email, "password": "password1"}).json()
    return {"Authorization": f"Bearer {data['token']}"}


def add(client, headers, title):
    client.post("/lesson", json={"title": title, "text": "Some text."}, headers=headers)


def test_list_shows_only_own_resources(client):
    mine, theirs = login_headers(client), login_headers(client)
    add(client, mine, "My lesson")
    add(client, theirs, "Their lesson")
    titles = [item["title"] for item in client.get("/lessons", headers=mine).json()]
    assert titles == ["My lesson"]


def test_remove_own_resource(client):
    headers = login_headers(client)
    add(client, headers, "To remove")
    item = client.get("/lessons", headers=headers).json()[0]
    assert client.delete(f"/lessons/{item['id']}", headers=headers).status_code == 200
    assert client.get("/lessons", headers=headers).json() == []


def test_cannot_remove_another_users_resource(client):
    owner, other = login_headers(client), login_headers(client)
    add(client, owner, "Keep me")
    item = client.get("/lessons", headers=owner).json()[0]
    assert client.delete(f"/lessons/{item['id']}", headers=other).status_code == 404
    assert len(client.get("/lessons", headers=owner).json()) == 1


def test_remove_needs_login(client):
    assert client.delete("/lessons/1").status_code == 401
