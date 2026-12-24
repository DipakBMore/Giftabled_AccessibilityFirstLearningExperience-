from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base
from backend.app.models.user import utc_now


class Notebook(Base):
    __tablename__ = "notebooks"
    __table_args__ = (
        CheckConstraint("visibility IN ('public', 'private')", name="ck_notebooks_visibility"),
        CheckConstraint("status IN ('draft', 'processing', 'ready', 'failed')", name="ck_notebooks_status"),
    )

    notebook_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    notebook_title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    visibility: Mapped[str] = mapped_column(String(20), nullable=False, default="private")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    sources: Mapped[list["NotebookSource"]] = relationship(
        back_populates="notebook", cascade="all, delete-orphan", passive_deletes=True
    )
