from fastapi import Depends
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.user import User

CurrentUser = Depends(get_current_user)
DbSession = Depends(get_db)


def require_owner(resource, user: User, resource_name: str = "resource") -> None:
    if getattr(resource, "user_id", None) != user.user_id:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{resource_name} not found")


def require_active_user(user: User = get_current_user) -> User:
    return user
