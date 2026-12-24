from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.accessibility import FeatureOut, PreferenceUpdate, PreferencesBulkUpdate
from backend.app.services import accessibility_service

router = APIRouter(prefix="/accessibility", tags=["accessibility"])


@router.get("/features", response_model=list[FeatureOut])
def list_features(db: Session = Depends(get_db)):
    return accessibility_service.get_features(db)


@router.get("/preferences")
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return accessibility_service.get_preferences(db, user)


@router.get("/preferences/details")
def get_preference_details(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return accessibility_service.get_preference_details(db, user)


@router.put("/preferences")
def save_preferences(data: dict | PreferencesBulkUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    values = data.preferences if isinstance(data, PreferencesBulkUpdate) else data
    return accessibility_service.save_preferences(db, user, values)


@router.put("/preferences/{feature_name}")
def set_preference(
    feature_name: str,
    data: PreferenceUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    value = data.value if data.value is not None else data.configuration.get("value") if data.configuration else data.is_enabled
    if value is None:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=422, detail="Provide value or configuration.value")
    pref = accessibility_service.set_preference(db, user, feature_name, value, data.is_enabled)
    return {
        "feature_name": feature_name,
        "is_enabled": pref.is_enabled,
        "configuration": pref.configuration,
        "updated_at": pref.updated_at,
    }
