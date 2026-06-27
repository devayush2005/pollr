import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from backend.main import app

client = TestClient(app)

MOCK_USER = {"user_id": "user-123", "username": "testuser"}
MOCK_POLL = {
    "id": "poll-abc",
    "creator_id": "user-123",
    "question": "Best language?",
    "options": ["Python", "Go", "Rust"],
    "vote_counts": [10, 5, 3],
    "total_votes": 18,
    "status": "active",
    "visibility": "public",
    "closes_at": None,
    "created_at": "2025-04-01T10:00:00",
}


def auth_headers():
    from jose import jwt
    from backend.config import settings
    token = jwt.encode({"sub": "user-123", "username": "testuser"}, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return {"Authorization": f"Bearer {token}"}


@patch("backend.routers.polls.get_admin_db")
def test_list_polls(mock_db):
    mock_client = MagicMock()
    mock_db.return_value = mock_client
    mock_client.table.return_value.select.return_value.eq.return_value.order.return_value.execute.return_value.data = [MOCK_POLL]
    mock_client.table.return_value.select.return_value.eq.return_value.execute.return_value.data = []

    resp = client.get("/polls")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


@patch("backend.routers.polls.get_admin_db")
def test_create_poll_requires_auth(mock_db):
    resp = client.post("/polls", json={"question": "Test?", "options": ["A", "B"]})
    assert resp.status_code == 403


@patch("backend.routers.polls.get_admin_db")
def test_create_poll(mock_db):
    mock_client = MagicMock()
    mock_db.return_value = mock_client
    new_poll = {**MOCK_POLL, "vote_counts": [0, 0, 0], "total_votes": 0}
    mock_client.table.return_value.insert.return_value.execute.return_value.data = [new_poll]

    resp = client.post(
        "/polls",
        json={"question": "Best language?", "options": ["Python", "Go", "Rust"]},
        headers=auth_headers(),
    )
    assert resp.status_code == 201
    assert resp.json()["question"] == "Best language?"


@patch("backend.routers.polls.get_admin_db")
def test_get_poll(mock_db):
    mock_client = MagicMock()
    mock_db.return_value = mock_client
    mock_client.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data = MOCK_POLL
    mock_client.table.return_value.select.return_value.eq.return_value.execute.return_value.data = []

    resp = client.get("/polls/poll-abc")
    assert resp.status_code == 200
    assert resp.json()["id"] == "poll-abc"


@patch("backend.routers.polls.get_admin_db")
def test_delete_poll_wrong_user(mock_db):
    mock_client = MagicMock()
    mock_db.return_value = mock_client
    mock_client.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data = {
        "creator_id": "other-user-999"
    }
    resp = client.delete("/polls/poll-abc", headers=auth_headers())
    assert resp.status_code == 403
