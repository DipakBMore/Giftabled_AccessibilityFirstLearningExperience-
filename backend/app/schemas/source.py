from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TextSourceCreate(BaseModel):
    notebook_id: UUID
    source_title: str | None = Field(default=None, max_length=255)
    source_text: str = Field(min_length=1)


class UrlSourceCreate(BaseModel):
    notebook_id: UUID
    source_title: str | None = Field(default=None, max_length=255)
    source_url: str = Field(min_length=5)


class ProcessingJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: UUID
    source_id: UUID
    processing_status: str
    processing_step: str | None
    chunk_count: int | None
    embedding_model: str | None
    vector_database: str | None
    vector_collection: str | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source_id: UUID
    notebook_id: UUID
    source_type: str
    source_title: str | None
    source_text: str | None
    source_url: str | None
    file_name: str | None
    file_path: str | None
    file_type: str | None
    file_size: int | None
    processing_status: str
    source_version: int
    created_at: datetime
    updated_at: datetime
    jobs: list[ProcessingJobOut] = Field(default_factory=list)
