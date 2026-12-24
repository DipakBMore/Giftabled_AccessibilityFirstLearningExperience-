from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.notebook_source import NotebookSource, SourceProcessingJob
from backend.app.schemas.source import TextSourceCreate, UrlSourceCreate
from backend.app.services.notebook_service import get_model
from backend.app.services.rag_service import RAGService
from backend.app.utils.validators import clean_text, validate_http_url


def add_text(db: Session, user_id: UUID, data: TextSourceCreate, rag: RAGService) -> dict:
    notebook = get_model(db, data.notebook_id, user_id, require_owner=True)
    cleaned = clean_text(data.source_text)
    if not cleaned:
        raise HTTPException(status_code=422, detail="Source text cannot be empty")
    source = NotebookSource(
        notebook_id=notebook.notebook_id,
        source_type="text",
        source_title=(data.source_title or "Text source").strip()[:255],
        source_text=cleaned,
        processing_status="pending",
    )
    db.add(source)
    db.commit()
    rag.process_source(db, source)
    return get(db, source.source_id, user_id)


def add_url(db: Session, user_id: UUID, data: UrlSourceCreate, rag: RAGService) -> dict:
    notebook = get_model(db, data.notebook_id, user_id, require_owner=True)
    url = validate_http_url(data.source_url)
    source = NotebookSource(
        notebook_id=notebook.notebook_id,
        source_type="url",
        source_title=(data.source_title or url).strip()[:255],
        source_url=url,
        processing_status="pending",
    )
    db.add(source)
    db.commit()
    rag.process_source(db, source)
    return get(db, source.source_id, user_id)


def add_document(
    db: Session,
    user_id: UUID,
    notebook_id: UUID,
    path: str,
    file_name: str,
    file_size: int,
    file_type: str,
    source_title: str | None,
    rag: RAGService,
) -> dict:
    notebook = get_model(db, notebook_id, user_id, require_owner=True)
    source = NotebookSource(
        notebook_id=notebook.notebook_id,
        source_type="document",
        source_title=(source_title or file_name).strip()[:255],
        file_name=file_name,
        file_path=path,
        file_type=file_type,
        file_size=file_size,
        processing_status="pending",
    )
    db.add(source)
    db.commit()
    rag.process_source(db, source)
    return get(db, source.source_id, user_id)


def list_sources(db: Session, notebook_id: UUID, user_id: UUID) -> list[dict]:
    get_model(db, notebook_id, user_id)
    rows = db.scalars(
        select(NotebookSource)
        .where(NotebookSource.notebook_id == notebook_id)
        .order_by(NotebookSource.created_at.desc())
    ).all()
    return [get(db, row.source_id, user_id) for row in rows]


def get(db: Session, source_id: UUID, user_id: UUID) -> dict:
    source = db.get(NotebookSource, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    get_model(db, source.notebook_id, user_id)
    jobs = db.scalars(
        select(SourceProcessingJob)
        .where(SourceProcessingJob.source_id == source.source_id)
        .order_by(SourceProcessingJob.created_at.desc())
    ).all()
    return {
        "source_id": source.source_id,
        "notebook_id": source.notebook_id,
        "source_type": source.source_type,
        "source_title": source.source_title,
        "source_text": source.source_text,
        "source_url": source.source_url,
        "file_name": source.file_name,
        "file_path": source.file_path,
        "file_type": source.file_type,
        "file_size": source.file_size,
        "processing_status": source.processing_status,
        "source_version": source.source_version,
        "created_at": source.created_at,
        "updated_at": source.updated_at,
        "jobs": [
            {
                "job_id": j.job_id,
                "source_id": j.source_id,
                "processing_status": j.processing_status,
                "processing_step": j.processing_step,
                "chunk_count": j.chunk_count,
                "embedding_model": j.embedding_model,
                "vector_database": j.vector_database,
                "vector_collection": j.vector_collection,
                "error_message": j.error_message,
                "started_at": j.started_at,
                "completed_at": j.completed_at,
                "created_at": j.created_at,
            }
            for j in jobs
        ],
    }


def reprocess(db: Session, source_id: UUID, user_id: UUID, rag: RAGService) -> dict:
    source = db.get(NotebookSource, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    get_model(db, source.notebook_id, user_id, require_owner=True)
    source.source_version += 1
    source.processing_status = "pending"
    db.commit()
    rag.process_source(db, source)
    return get(db, source.source_id, user_id)


def delete(db: Session, source_id: UUID, user_id: UUID, rag: RAGService) -> None:
    source = db.get(NotebookSource, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    get_model(db, source.notebook_id, user_id, require_owner=True)
    rag.remove_source(source.notebook_id, source.source_id)
    db.delete(source)
    db.commit()
