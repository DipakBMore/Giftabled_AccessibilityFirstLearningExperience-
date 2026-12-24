from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AttemptStart(BaseModel):
    pass


class ResponseSave(BaseModel):
    question_id: UUID
    answer_text: str | None = None
    selected_option_ids: list[UUID] = Field(default_factory=list)


class AttemptSubmit(BaseModel):
    responses: list[ResponseSave] = Field(default_factory=list)
    ai_evaluate_descriptive: bool = False


class SelectedOptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    response_id: UUID
    question_id: UUID
    option_id: UUID


class ResponseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    response_id: UUID
    attempt_id: UUID
    question_id: UUID
    answer_text: str | None
    marks_awarded: Decimal | None
    feedback: str | None
    selected_options: list[SelectedOptionOut] = Field(default_factory=list)


class AttemptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    attempt_id: UUID
    activity_id: UUID
    user_id: UUID
    attempt_number: int
    started_at: datetime | None
    submitted_at: datetime | None
    attempt_status: str
    obtained_marks: Decimal | None
    responses: list[ResponseOut] = Field(default_factory=list)
