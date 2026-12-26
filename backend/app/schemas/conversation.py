from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    notebook_id: UUID
    conversation_title: str | None = Field(default=None, max_length=255)


class MessageCreate(BaseModel):
    content: str = Field(min_length=1)
    message_type: str = Field(default="text", pattern="^(text|chapter|summary|question)$")
    intent: str = Field(default="auto", pattern="^(auto|chapter|next|summary|question|chat)$")


class MessageSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source_reference_id: UUID
    message_id: UUID
    source_id: UUID
    chunk_identifier: str | None
    page_number: int | None
    relevance_score: float | None
    created_at: datetime
    source_title: str | None = None
    excerpt: str | None = None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message_id: UUID
    conversation_id: UUID
    role: str
    message_type: str
    message_content: str | None
    message_metadata: dict | None
    created_at: datetime
    sources: list[MessageSourceOut] = Field(default_factory=list)


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conversation_id: UUID
    notebook_id: UUID
    user_id: UUID
    conversation_title: str | None
    created_at: datetime
    updated_at: datetime
    messages: list[MessageOut] = Field(default_factory=list)
