from fastapi import APIRouter, HTTPException, status
from datetime import datetime, timedelta, timezone
from jose import jwt
from passlib.context import CryptContext

from backend.config import settings
from backend.database import get_admin_db
from backend.models.schemas import RegisterRequest, LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _make_token(user_id: str, username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode(
        {"sub": user_id, "username": username, "exp": expire},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(body: RegisterRequest):
    db = get_admin_db()

    # Check username taken
    existing = db.table("profiles").select("id").eq("username", body.username).execute()
    if existing.data:
        raise HTTPException(status_code=400, detail="Username already taken")

    # Create Supabase auth user
    try:
        auth_resp = db.auth.admin.create_user({
            "email": body.email,
            "password": body.password,
            "email_confirm": True,
        })
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    user_id = auth_resp.user.id

    # Insert profile row
    db.table("profiles").insert({"id": user_id, "username": body.username}).execute()

    token = _make_token(user_id, body.username)
    return TokenResponse(access_token=token, user_id=user_id, username=body.username)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    db = get_admin_db()
    try:
        auth_resp = db.auth.sign_in_with_password({"email": body.email, "password": body.password})
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    user_id = auth_resp.user.id
    profile = db.table("profiles").select("username").eq("id", user_id).single().execute()
    username = profile.data["username"]

    token = _make_token(user_id, username)
    return TokenResponse(access_token=token, user_id=user_id, username=username)


@router.post("/logout", status_code=204)
def logout():
    # JWT is stateless; client just discards the token.
    return
