import hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from backend.database import get_db
from backend.models import AuthSession, User

SESSION_DAYS = 7  # a login lasts this long, then the user must log in again


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000)
    return f"{salt}${digest.hex()}"


def verify(password, stored):
    return hmac.compare_digest(hash_password(password, stored.split("$")[0]), stored)


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(authorization: str = Header(""), db=Depends(get_db)):
    token = authorization.removeprefix("Bearer ").strip()
    session = db.scalar(select(AuthSession).where(AuthSession.token == token_hash(token))) if token else None
    if session is None or session.created < utc_now() - timedelta(days=SESSION_DAYS):
        raise HTTPException(401, "Please log in again")
    return db.get(User, session.user_id)
