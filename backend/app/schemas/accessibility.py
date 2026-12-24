from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class FeatureOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    feature_id: int
    feature_name: str
    category: str | None
    description: str | None
    is_available: bool
    type: str = "boolean"
    default: object = None
    choices: list[str] | None = None


class PreferenceItemOut(BaseModel):
    feature_name: str
    category: str | None
    description: str | None
    is_enabled: bool
    configuration: dict | None
    updated_at: datetime | None


class PreferenceUpdate(BaseModel):
    is_enabled: bool | None = None
    configuration: dict | None = None
    value: object = None


class PreferencesBulkUpdate(BaseModel):
    preferences: dict[str, object]
