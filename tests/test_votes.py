import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from backend.main import app

client = TestClient(app)

MOCK_POLL = {
    "id": "poll-abc",
    "creator_id": "user-123",
    "question": "Best language?",
    "options": ["Python", "Go", "Rust"],
    "status": "active",
}

MOCK_VOTE = {
    "id": "vote-xyz",
    "poll_id": "poll-abc",
    "voter_id": "user-123",
    "option_index": 0,
    "voted_at": "2025-04-01T12:00:00",
}


def auth_headers():
    from jose import jwt
    from backend.config import settings
    token = jwt.encode({"sub": "user-123", "username": "testuser"}, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return {"Authorization": f"Bearer {token}"}


@patch("backend.routers.votes.get_admin_db")
def test_cast_vote(mock_db):
    mock_client = MagicMock()
    mock_db.return_value = mock_client
    mock_client.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data = MOCK_POLL
    # No existing vote
    mock_client.table.return_value.select.return_value.eq.return_value.eq.return_value.execute.return_value.data = []
    mock_client.table.return_value.insert.return_value.execute.return_value.data = [MOCK_VOTE]

    resp = client.post(
        "/votes",
        json={"poll_id": "poll-abc", "option_index": 0},
        headers=auth_headers(),
    )
    assert resp.status_code == 201
    assert resp.json()["option_index"] == 0


@patch("backend.routers.votes.get_admin_db")
def test_duplicate_vote_rejected(mock_db):
    mock_client = MagicMock()
    mock_db.return_value = mock_client
    mock_client.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data = MOCK_POLL
    # Existing vote found
    mock_client.table.return_value.select.return_value.eq.return_value.eq.return_value.execute.return_value.data = [MOCK_VOTE]

    resp = client.post(
        "/votes",
        json={"poll_id": "poll-abc", "option_index": 1},
        headers=auth_headers(),
    )
    assert resp.status_code == 409


@patch("backend.routers.votes.get_admin_db")
def test_vote_on_closed_poll(mock_db):
    mock_client = MagicMock()
    mock_db.return_value = mock_client
    closed_poll = {**MOCK_POLL, "status": "closed"}
    mock_client.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data = closed_poll

    resp = client.post(
        "/votes",
        json={"poll_id": "poll-abc", "option_index": 0},
        headers=auth_headers(),
    )
    assert resp.status_code == 400


@patch("backend.routers.votes.get_admin_db")
def test_vote_stats(mock_db):
    mock_client = MagicMock()
    mock_db.return_value = mock_client
    mock_client.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data = MOCK_POLL
    mock_client.table.return_value.select.return_value.eq.return_value.execute.return_value.data = [
        {"option_index": 0, "voter_id": "user-123"},
        {"option_index": 0, "voter_id": "user-456"},
        {"option_index": 2, "voter_id": "user-789"},
    ]
    resp = client.get("/votes/stats/poll-abc", headers=auth_headers())
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_votes"] == 3
    assert body["vote_counts"][0] == 2
    assert body["user_vote"] == 0
