from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base
from backend.app.models.user import utc_now


class ActivityAttempt(Base):
    __tablename__ = "activity_attempts"
    __table_args__ = (
        CheckConstraint(
            "attempt_status IN ('in_progress', 'submitted', 'evaluated')", name="ck_attempts_status"
        ),
        UniqueConstraint("activity_id", "user_id", "attempt_number", name="uq_attempt_number"),
    )

    attempt_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    activity_id: Mapped[UUID] = mapped_column(
        ForeignKey("activities.activity_id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=utc_now)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempt_status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")
    obtained_marks: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))

    responses: Mapped[list["QuestionResponse"]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan", passive_deletes=True
    )


class QuestionResponse(Base):
    __tablename__ = "question_responses"
    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),
        UniqueConstraint("response_id", "question_id", name="uq_response_question"),
    )

    response_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    attempt_id: Mapped[UUID] = mapped_column(
        ForeignKey("activity_attempts.attempt_id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[UUID] = mapped_column(
        ForeignKey("activity_questions.question_id", ondelete="CASCADE"), nullable=False, index=True
    )
    answer_text: Mapped[str | None] = mapped_column(Text)
    marks_awarded: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    feedback: Mapped[str | None] = mapped_column(Text)

    attempt: Mapped[ActivityAttempt] = relationship(back_populates="responses")
    selected_options: Mapped[list["ResponseSelectedOption"]] = relationship(
        back_populates="response", cascade="all, delete-orphan", passive_deletes=True
    )


class ResponseSelectedOption(Base):
    __tablename__ = "response_selected_options"
    __table_args__ = (
        ForeignKeyConstraint(
            ["response_id", "question_id"],
            ["question_responses.response_id", "question_responses.question_id"],
            ondelete="CASCADE",
            name="fk_selected_response_question",
        ),
        ForeignKeyConstraint(
            ["question_id", "option_id"],
            ["question_options.question_id", "question_options.option_id"],
            ondelete="CASCADE",
            name="fk_selected_question_option",
        ),
        UniqueConstraint("response_id", "option_id", name="uq_response_option"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    response_id: Mapped[UUID] = mapped_column(nullable=False, index=True)
    question_id: Mapped[UUID] = mapped_column(nullable=False, index=True)
    option_id: Mapped[UUID] = mapped_column(nullable=False, index=True)

    response: Mapped[QuestionResponse] = relationship(back_populates="selected_options")
