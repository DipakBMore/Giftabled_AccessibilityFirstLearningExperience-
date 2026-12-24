from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ActivityCreate(BaseModel):
    activity_title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    activity_type: str = Field(default="assignment", pattern="^(assignment|assessment)$")
    notebook_id: UUID | None = None
    visibility: str = Field(default="private", pattern="^(public|private)$")
    status: str = Field(default="draft", pattern="^(draft|published|archived)$")
    total_marks: Decimal | None = None
    duration_minutes: int | None = Field(default=None, ge=1)
    due_at: datetime | None = None


class ActivityUpdate(BaseModel):
    activity_title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    activity_type: str | None = Field(default=None, pattern="^(assignment|assessment)$")
    visibility: str | None = Field(default=None, pattern="^(public|private)$")
    status: str | None = Field(default=None, pattern="^(draft|published|archived)$")
    total_marks: Decimal | None = None
    duration_minutes: int | None = Field(default=None, ge=1)
    due_at: datetime | None = None


class QuestionCreate(BaseModel):
    question_text: str = Field(min_length=1)
    question_type: str = Field(pattern="^(mcq|descriptive)$")
    marks: Decimal = Field(default=Decimal("1.00"), ge=0)
    sequence_order: int | None = None
    expected_answer: str | None = None
    explanation: str | None = None


class QuestionUpdate(BaseModel):
    question_text: str | None = Field(default=None, min_length=1)
    marks: Decimal | None = Field(default=None, ge=0)
    sequence_order: int | None = None
    expected_answer: str | None = None
    explanation: str | None = None


class OptionCreate(BaseModel):
    option_text: str = Field(min_length=1)
    is_correct: bool = False
    sequence_order: int | None = None


class OptionUpdate(BaseModel):
    option_text: str | None = Field(default=None, min_length=1)
    is_correct: bool | None = None
    sequence_order: int | None = None


class OptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    option_id: UUID
    question_id: UUID
    option_text: str
    is_correct: bool
    sequence_order: int | None


class OptionPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    option_id: UUID
    question_id: UUID
    option_text: str
    sequence_order: int | None


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    question_id: UUID
    activity_id: UUID
    question_text: str
    question_type: str
    marks: Decimal | None
    sequence_order: int | None
    expected_answer: str | None = None
    explanation: str | None = None
    options: list[OptionOut] = Field(default_factory=list)


class QuestionPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    question_id: UUID
    activity_id: UUID
    question_text: str
    question_type: str
    marks: Decimal | None
    sequence_order: int | None
    options: list[OptionPublicOut] = Field(default_factory=list)


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    activity_id: UUID
    user_id: UUID
    notebook_id: UUID | None
    activity_title: str
    description: str | None
    activity_type: str
    visibility: str
    status: str
    total_marks: Decimal | None
    duration_minutes: int | None
    due_at: datetime | None
    created_at: datetime
    updated_at: datetime
    questions: list[QuestionOut] = Field(default_factory=list)


class ActivityPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    activity_id: UUID
    user_id: UUID
    notebook_id: UUID | None
    activity_title: str
    description: str | None
    activity_type: str
    visibility: str
    status: str
    total_marks: Decimal | None
    duration_minutes: int | None
    due_at: datetime | None
    created_at: datetime
    updated_at: datetime
    questions: list[QuestionPublicOut] = Field(default_factory=list)
