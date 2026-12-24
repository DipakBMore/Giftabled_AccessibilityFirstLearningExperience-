from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base
from backend.app.models.user import utc_now


class NotebookSource(Base):
    __tablename__ = "notebook_sources"
    __table_args__ = (
        CheckConstraint("source_type IN ('text', 'url', 'document')", name="ck_sources_type"),
        CheckConstraint(
            "processing_status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_sources_processing_status",
        ),
        CheckConstraint(
            "(source_type = 'text' AND source_text IS NOT NULL AND length(trim(source_text)) > 0) OR "
            "(source_type = 'url' AND source_url IS NOT NULL AND length(trim(source_url)) > 0) OR "
            "(source_type = 'document' AND file_name IS NOT NULL AND file_path IS NOT NULL)",
            name="ck_sources_type_data",
        ),
    )

    source_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    notebook_id: Mapped[UUID] = mapped_column(
        ForeignKey("notebooks.notebook_id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)
    source_title: Mapped[str | None] = mapped_column(String(255))
    source_text: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    file_name: Mapped[str | None] = mapped_column(String(255))
    file_path: Mapped[str | None] = mapped_column(Text)
    file_type: Mapped[str | None] = mapped_column(String(50))
    file_size: Mapped[int | None] = mapped_column(BigInteger)
    processing_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    source_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    notebook: Mapped["Notebook"] = relationship(back_populates="sources")
    jobs: Mapped[list["SourceProcessingJob"]] = relationship(
        back_populates="source", cascade="all, delete-orphan", passive_deletes=True
    )


class SourceProcessingJob(Base):
    __tablename__ = "source_processing_jobs"
    __table_args__ = (
        CheckConstraint(
            "processing_status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_jobs_processing_status",
        ),
    )

    job_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    source_id: Mapped[UUID] = mapped_column(
        ForeignKey("notebook_sources.source_id", ondelete="CASCADE"), nullable=False, index=True
    )
    processing_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    processing_step: Mapped[str | None] = mapped_column(String(100))
    chunk_count: Mapped[int | None] = mapped_column(Integer)
    embedding_model: Mapped[str | None] = mapped_column(String(150))
    vector_database: Mapped[str | None] = mapped_column(String(50))
    vector_collection: Mapped[str | None] = mapped_column(String(255))
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    source: Mapped[NotebookSource] = relationship(back_populates="jobs")
