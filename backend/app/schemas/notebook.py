from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class NotebookCreate(BaseModel):
    notebook_title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    visibility: str = Field(default="private", pattern="^(public|private)$")


class NotebookUpdate(BaseModel):
    notebook_title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    visibility: str | None = Field(default=None, pattern="^(public|private)$")
    status: str | None = Field(default=None, pattern="^(draft|processing|ready|failed)$")


class NotebookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    notebook_id: UUID
    user_id: UUID
    notebook_title: str
    description: str | None
    visibility: str
    status: str
    created_at: datetime
    updated_at: datetime
    source_count: int = 0
