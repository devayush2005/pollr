from __future__ import annotations
from pydantic import BaseModel, Field, field_validator
from typing import Literal
from datetime import datetime


# ── Auth ────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: str
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    username: str


# ── Polls ────────────────────────────────────────────────────────────────────

class PollCreate(BaseModel):
    question: str = Field(min_length=5, max_length=300)
    options: list[str] = Field(min_length=2, max_length=10)
    visibility: Literal["public", "team", "private"] = "public"
    closes_at: datetime | None = None

    @field_validator("options")
    @classmethod
    def options_not_empty(cls, v: list[str]) -> list[str]:
        cleaned = [o.strip() for o in v if o.strip()]
        if len(cleaned) < 2:
            raise ValueError("At least 2 non-empty options required")
        return cleaned


class PollOut(BaseModel):
    id: str
    creator_id: str
    question: str
    options: list[str]
    status: str
    visibility: str
    closes_at: datetime | None
    created_at: datetime
    total_votes: int = 0
    vote_counts: list[int] = []


class PollUpdate(BaseModel):
    status: Literal["active", "closed"] | None = None
    closes_at: datetime | None = None


# ── Votes ────────────────────────────────────────────────────────────────────

class VoteCreate(BaseModel):
    poll_id: str
    option_index: int = Field(ge=0)


class VoteOut(BaseModel):
    id: str
    poll_id: str
    voter_id: str
    option_index: int
    voted_at: datetime


class PollStats(BaseModel):
    poll_id: str
    question: str
    options: list[str]
    vote_counts: list[int]
    total_votes: int
    percentages: list[float]
    status: str
    user_vote: int | None = None
