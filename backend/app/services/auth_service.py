from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.security import create_access_token, hash_password, verify_password
from backend.app.models.user import User, UserProfile
from backend.app.schemas.user import TokenResponse, UserLogin, UserRegister
from backend.app.services.accessibility_catalog import seed_accessibility_features
from backend.app.services.accessibility_service import ensure_default_preferences


def register(db: Session, data: UserRegister) -> TokenResponse:
    seed_accessibility_features(db)
    email = data.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This email is already registered")
    user = User(email=email, password_hash=hash_password(data.password))
    db.add(user)
    db.flush()
    db.add(UserProfile(user_id=user.user_id))
    ensure_default_preferences(db, user)
    db.commit()
    return TokenResponse(token=create_access_token(user.user_id), expires_in=60 * 24 * 7)


def login(db: Session, data: UserLogin) -> TokenResponse:
    from fastapi import HTTPException, status

    email = data.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Wrong email or password")
    if user.account_status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is not active")
    ensure_default_preferences(db, user)
    db.commit()
    return TokenResponse(token=create_access_token(user.user_id), expires_in=60 * 24 * 7)
