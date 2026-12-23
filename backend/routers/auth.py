import secrets
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from backend.database import get_db
from backend.models import AuthSession, User
from backend.security import hash_password, token_hash, utc_now, verify
from services.preferences import DEFAULTS

router = APIRouter()


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=8, max_length=100)


def start_session(user, db):
    db.add(user)
    db.flush()  # gives a new user its id
    token = secrets.token_urlsafe(32)
    db.add(AuthSession(user_id=user.id, token=token_hash(token), created=utc_now()))
    db.commit()
    return {"token": token, "preferences": {**DEFAULTS, **(user.preferences or {})}}


@router.post("/register")
def register(data: Login, db=Depends(get_db)):
    email = data.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "This email is already registered")
    user = User(email=email, password=hash_password(data.password), preferences=dict(DEFAULTS))
    return start_session(user, db)


@router.post("/login")
def login(data: Login, db=Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.strip().lower()))
    if not user or not verify(data.password, user.password):
        raise HTTPException(401, "Wrong email or password")
    return start_session(user, db)


@router.post("/logout")
def logout(authorization: str = Header(""), db=Depends(get_db)):
    token = authorization.removeprefix("Bearer ").strip()
    if token:
        db.execute(delete(AuthSession).where(AuthSession.token == token_hash(token)))
        db.commit()
    return {"ok": True}
