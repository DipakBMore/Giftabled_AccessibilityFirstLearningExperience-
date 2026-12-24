from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.accessibility import AccessibilityFeature
from services.preferences import feature_catalog


CATALOG = {item["feature_name"]: item for item in feature_catalog()}


def seed_accessibility_features(db: Session) -> int:
    """Idempotently populate the master table from the frontend's own option catalog."""
    added = 0
    for item in feature_catalog():
        exists = db.scalar(select(AccessibilityFeature).where(AccessibilityFeature.feature_name == item["feature_name"]))
        if exists is None:
            db.add(AccessibilityFeature(
                feature_name=item["feature_name"],
                category=item["category"],
                description=item["description"],
                is_available=True,
            ))
            added += 1
    if added:
        db.commit()
    return added


def metadata_for(feature_name: str) -> dict:
    return CATALOG.get(feature_name, {"type": "boolean", "default": False, "choices": None})
