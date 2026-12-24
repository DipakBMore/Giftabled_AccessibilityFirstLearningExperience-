from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.ai_conversation import AIConversation, AIMessage, AIMessageSource
from backend.app.models.notebook import Notebook
from backend.app.models.notebook_source import NotebookSource, SourceProcessingJob
from backend.app.services.chroma_store import ChromaStore
from backend.app.services.document_processor import chunk_pages, extract_from_file, extract_from_url
from backend.app.services.embedding_service import EmbeddingService
from backend.app.services.llm_service import LLMService


def can_access_notebook(notebook: Notebook, user_id: UUID) -> bool:
    return notebook.user_id == user_id or notebook.visibility == "public"


def authorized_source_ids(db: Session, notebook: Notebook, user_id: UUID) -> list[UUID]:
    if not can_access_notebook(notebook, user_id):
        return []
    rows = db.scalars(
        select(NotebookSource.source_id).where(
            NotebookSource.notebook_id == notebook.notebook_id,
            NotebookSource.processing_status == "completed",
        )
    ).all()
    return list(rows)


class RAGService:
    def __init__(self, store: ChromaStore | None = None, llm: LLMService | None = None):
        self.store = store or ChromaStore(EmbeddingService())
        self.llm = llm or LLMService()

    def process_source(self, db: Session, source: NotebookSource) -> SourceProcessingJob:
        job = SourceProcessingJob(
            source_id=source.source_id,
            processing_status="processing",
            processing_step="extract",
            embedding_model=settings.embedding_model,
            vector_database="chromadb",
            vector_collection=self.store.collection_name(source.notebook_id),
            started_at=datetime.now(timezone.utc),
        )
        db.add(job)
        source.processing_status = "processing"
        db.commit()
        try:
            if source.source_type == "text":
                pages = [(source.source_text or "", None)]
            elif source.source_type == "url":
                pages = extract_from_url(source.source_url)
            else:
                pages = extract_from_file(source.file_path, source.file_name or "document", source.file_type or "")

            job.processing_step = "clean_and_chunk"
            chunks = chunk_pages(pages, str(source.source_id), settings.chunk_size, settings.chunk_overlap)
            if not chunks:
                raise ValueError("No readable text was found in this source")

            job.processing_step = "embed_and_store"
            self.store.add_chunks(source.notebook_id, source.source_id, source.source_version, chunks)

            job.processing_status = "completed"
            job.processing_step = "done"
            job.chunk_count = len(chunks)
            job.completed_at = datetime.now(timezone.utc)
            source.processing_status = "completed"
            notebook = db.get(Notebook, source.notebook_id)
            if notebook:
                notebook.status = "ready"
        except Exception as exc:
            job.processing_status = "failed"
            job.processing_step = "failed"
            job.error_message = str(exc)[:1000]
            job.completed_at = datetime.now(timezone.utc)
            source.processing_status = "failed"
            notebook = db.get(Notebook, source.notebook_id)
            if notebook:
                notebook.status = "failed"
        db.commit()
        db.refresh(job)
        return job

    def remove_source(self, notebook_id: UUID, source_id: UUID) -> None:
        self.store.delete_source(notebook_id, source_id)

    def remove_notebook(self, notebook_id: UUID) -> None:
        self.store.delete_notebook(notebook_id)

    def teach(
        self,
        db: Session,
        conversation: AIConversation,
        user_id: UUID,
        question: str,
        intent: str,
    ) -> AIMessage:
        notebook = db.get(Notebook, conversation.notebook_id)
        allowed = authorized_source_ids(db, notebook, user_id)
        user_message = AIMessage(
            conversation_id=conversation.conversation_id,
            role="user",
            message_type="text",
            message_content=question,
        )
        db.add(user_message)
        db.flush()

        history_rows = db.scalars(
            select(AIMessage)
            .where(AIMessage.conversation_id == conversation.conversation_id)
            .order_by(AIMessage.created_at, AIMessage.message_id)
        ).all()
        history = [
            {
                "role": m.role,
                "message_type": m.message_type,
                "message_content": m.message_content,
                "message_metadata": m.message_metadata,
            }
            for m in history_rows if m.message_id != user_message.message_id
        ]

        hits = self.store.query(notebook.notebook_id, question, allowed, n_results=8)
        if intent in ("chapter", "next", "auto"):
            chunks = self.store.all_chunks(notebook.notebook_id, allowed)
            chunks = chunks or hits
        else:
            chunks = hits or self.store.all_chunks(notebook.notebook_id, allowed)

        content, message_type, metadata, references = self.llm.teach(
            notebook_title=notebook.notebook_title,
            chunks=chunks,
            question=question,
            intent=intent,
            history=history,
        )
        metadata["notebook_id"] = str(notebook.notebook_id)
        assistant = AIMessage(
            conversation_id=conversation.conversation_id,
            role="assistant",
            message_type=message_type,
            message_content=content,
            message_metadata=metadata,
        )
        db.add(assistant)
        db.flush()
        seen = set()
        for ref in references:
            source_id = ref.get("source_id")
            if not source_id or str(source_id) not in {str(s) for s in allowed}:
                continue
            key = (str(source_id), ref.get("chunk_identifier"))
            if key in seen:
                continue
            seen.add(key)
            db.add(AIMessageSource(
                message_id=assistant.message_id,
                source_id=UUID(str(source_id)),
                chunk_identifier=ref.get("chunk_identifier"),
                page_number=ref.get("page_number") or None,
                relevance_score=Decimal(str(ref.get("relevance_score") or 0.5)),
            ))
        db.commit()
        db.refresh(assistant)
        return assistant
