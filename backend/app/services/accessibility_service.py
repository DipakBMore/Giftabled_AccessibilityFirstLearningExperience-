from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.accessibility import AccessibilityFeature, UserFeaturePreference
from backend.app.models.user import User
from backend.app.schemas.accessibility import FeatureOut
from backend.app.services.accessibility_catalog import metadata_for, seed_accessibility_features


def ensure_default_preferences(db: Session, user: User) -> None:
    seed_accessibility_features(db)
    features = db.scalars(select(AccessibilityFeature).where(AccessibilityFeature.is_available.is_(True))).all()
    existing = {
        row.feature_id
        for row in db.scalars(select(UserFeaturePreference).where(UserFeaturePreference.user_id == user.user_id))
    }
    for feature in features:
        if feature.feature_id in existing:
            continue
        meta = metadata_for(feature.feature_name)
        default = meta["default"]
        is_enabled = bool(default) if meta["type"] == "boolean" else True
        db.add(UserFeaturePreference(
            user_id=user.user_id,
            feature_id=feature.feature_id,
            is_enabled=is_enabled,
            configuration={
                "type": meta["type"],
                "value": default,
                "default": default,
                "choices": meta["choices"],
            },
        ))


def get_features(db: Session) -> list[FeatureOut]:
    seed_accessibility_features(db)
    features = db.scalars(
        select(AccessibilityFeature).where(AccessibilityFeature.is_available.is_(True)).order_by(AccessibilityFeature.feature_id)
    ).all()
    out = []
    for f in features:
        meta = metadata_for(f.feature_name)
        out.append(FeatureOut(
            type=meta["type"],
            default=meta["default"],
            choices=meta["choices"],

            feature_id=f.feature_id,
            feature_name=f.feature_name,
            category=f.category,
            description=f.description,
            is_available=f.is_available,
        ))
    return out


def get_preferences(db: Session, user: User) -> dict[str, object]:
    ensure_default_preferences(db, user)
    rows = db.execute(
        select(AccessibilityFeature, UserFeaturePreference)
        .join(UserFeaturePreference, UserFeaturePreference.feature_id == AccessibilityFeature.feature_id)
        .where(UserFeaturePreference.user_id == user.user_id)
        .order_by(AccessibilityFeature.feature_id)
    ).all()
    values = {}
    for feature, pref in rows:
        cfg = pref.configuration or {}
        values[feature.feature_name] = cfg.get("value", pref.is_enabled)
    db.commit()
    return values


def get_preference_details(db: Session, user: User) -> list[dict]:
    ensure_default_preferences(db, user)
    rows = db.execute(
        select(AccessibilityFeature, UserFeaturePreference)
        .join(UserFeaturePreference, UserFeaturePreference.feature_id == AccessibilityFeature.feature_id)
        .where(UserFeaturePreference.user_id == user.user_id)
        .order_by(AccessibilityFeature.feature_id)
    ).all()
    out = []
    for feature, pref in rows:
        meta = metadata_for(feature.feature_name)
        out.append({
            "feature_name": feature.feature_name,
            "category": feature.category,
            "description": feature.description,
            "is_enabled": pref.is_enabled,
            "configuration": pref.configuration,
            "updated_at": pref.updated_at,
            "type": meta["type"],
            "choices": meta["choices"],
            "default": meta["default"],
        })
    db.commit()
    return out


def _validate_value(feature_name: str, value: object):
    meta = metadata_for(feature_name)
    if meta["type"] == "boolean":
        if not isinstance(value, bool):
            raise HTTPException(status_code=422, detail=f"{feature_name} must be true or false")
        return value, value, {"type": "boolean", "value": value, "default": meta["default"]}
    if value not in (meta["choices"] or []):
        raise HTTPException(
            status_code=422,
            detail=f"{feature_name} must be one of: {', '.join(meta['choices'] or [])}",
        )
    return True, value, {"type": "choice", "value": value, "default": meta["default"], "choices": meta["choices"]}


def set_preference(db: Session, user: User, feature_name: str, value: object, is_enabled: bool | None = None):
    feature = db.scalar(select(AccessibilityFeature).where(AccessibilityFeature.feature_name == feature_name))
    if feature is None or not feature.is_available:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Accessibility feature not found")
    enabled, final_value, config = _validate_value(feature_name, value)
    pref = db.scalar(
        select(UserFeaturePreference).where(
            UserFeaturePreference.user_id == user.user_id,
            UserFeaturePreference.feature_id == feature.feature_id,
        )
    )
    if pref is None:
        pref = UserFeaturePreference(user_id=user.user_id, feature_id=feature.feature_id)
        db.add(pref)
    pref.is_enabled = enabled if is_enabled is None else bool(is_enabled) and enabled
    pref.configuration = config
    db.commit()
    return pref


def save_preferences(db: Session, user: User, values: dict[str, object]) -> dict[str, object]:
    ensure_default_preferences(db, user)
    for name, value in values.items():
        feature = db.scalar(select(AccessibilityFeature).where(AccessibilityFeature.feature_name == name))
        if feature is None:
            continue
        set_preference(db, user, name, value)
    return get_preferences(db, user)
