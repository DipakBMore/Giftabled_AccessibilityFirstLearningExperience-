from fastapi import APIRouter, Depends

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.schemas.user import TokenResponse, UserLogin, UserOut, UserRegister
from backend.app.services import auth_service
from backend.app.models.user import User
from sqlalchemy.orm import Session

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
def register(data: UserRegister, db: Session = Depends(get_db)):
    return auth_service.register(db, data)


@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    return auth_service.login(db, data)


@router.post("/logout")
def logout(user: User = Depends(get_current_user)):
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
