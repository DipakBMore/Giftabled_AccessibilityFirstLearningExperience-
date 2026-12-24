from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base
from backend.app.models.user import utc_now


class Activity(Base):
    __tablename__ = "activities"
    __table_args__ = (
        CheckConstraint("activity_type IN ('assignment', 'assessment')", name="ck_activities_type"),
        CheckConstraint("visibility IN ('public', 'private')", name="ck_activities_visibility"),
        CheckConstraint("status IN ('draft', 'published', 'archived')", name="ck_activities_status"),
    )

    activity_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    notebook_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("notebooks.notebook_id", ondelete="SET NULL"), index=True
    )
    activity_title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    activity_type: Mapped[str] = mapped_column(String(30), nullable=False, default="assignment")
    visibility: Mapped[str] = mapped_column(String(20), nullable=False, default="private")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    total_marks: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    questions: Mapped[list["ActivityQuestion"]] = relationship(
        back_populates="activity", cascade="all, delete-orphan", passive_deletes=True
    )


class ActivityQuestion(Base):
    __tablename__ = "activity_questions"
    __table_args__ = (CheckConstraint("question_type IN ('mcq', 'descriptive')", name="ck_questions_type"),)

    question_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    activity_id: Mapped[UUID] = mapped_column(
        ForeignKey("activities.activity_id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(String(20), nullable=False)
    marks: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), default=Decimal("1.00"))
    sequence_order: Mapped[int | None] = mapped_column(Integer)
    expected_answer: Mapped[str | None] = mapped_column(Text)
    explanation: Mapped[str | None] = mapped_column(Text)

    activity: Mapped[Activity] = relationship(back_populates="questions")
    options: Mapped[list["QuestionOption"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", passive_deletes=True
    )


class QuestionOption(Base):
    __tablename__ = "question_options"
    __table_args__ = (UniqueConstraint("question_id", "option_id", name="uq_option_question"),)

    option_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    question_id: Mapped[UUID] = mapped_column(
        ForeignKey("activity_questions.question_id", ondelete="CASCADE"), nullable=False, index=True
    )
    option_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sequence_order: Mapped[int | None] = mapped_column(Integer)

    question: Mapped[ActivityQuestion] = relationship(back_populates="options")
