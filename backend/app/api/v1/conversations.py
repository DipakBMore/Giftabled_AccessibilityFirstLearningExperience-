from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.ai_conversation import AIConversation, AIMessage, AIMessageSource
from backend.app.models.notebook_source import NotebookSource
from backend.app.models.user import User
from backend.app.schemas.conversation import ConversationCreate, ConversationOut, MessageCreate, MessageOut, MessageSourceOut
from backend.app.services import get_rag_service, notebook_service
from backend.app.services.rag_service import RAGService

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _get_conversation(db: Session, conversation_id: UUID, user: User) -> AIConversation:
    conversation = db.get(AIConversation, conversation_id)
    if conversation is None or conversation.user_id != user.user_id:
        from fastapi import HTTPException

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    notebook_service.get_model(db, conversation.notebook_id, user.user_id)
    return conversation


def _serialize(db: Session, conversation: AIConversation) -> dict:
    messages = db.scalars(
        select(AIMessage)
        .where(AIMessage.conversation_id == conversation.conversation_id)
        .order_by(AIMessage.created_at, AIMessage.message_id)
    ).all()
    out_messages = []
    for msg in messages:
        refs = db.execute(
            select(AIMessageSource, NotebookSource.source_title)
            .join(NotebookSource, NotebookSource.source_id == AIMessageSource.source_id)
            .where(AIMessageSource.message_id == msg.message_id)
        ).all()
        details = ((msg.message_metadata or {}).get("source_details") or [])
        detail_map = {(str(d.get("source_id")), d.get("chunk_identifier")): d for d in details if isinstance(d, dict)}
        out_messages.append({
            "message_id": msg.message_id,
            "conversation_id": msg.conversation_id,
            "role": msg.role,
            "message_type": msg.message_type,
            "message_content": msg.message_content,
            "message_metadata": msg.message_metadata,
            "created_at": msg.created_at,
            "sources": [
                {
                    "source_reference_id": ref.source_reference_id,
                    "message_id": ref.message_id,
                    "source_id": ref.source_id,
                    "chunk_identifier": ref.chunk_identifier,
                    "page_number": ref.page_number,
                    "relevance_score": float(ref.relevance_score) if ref.relevance_score is not None else None,
                    "created_at": ref.created_at,
                    "source_title": title,
                    "excerpt": (detail_map.get((str(ref.source_id), ref.chunk_identifier)) or {}).get("excerpt"),
                }
                for ref, title in refs
            ],
        })
    return {
        "conversation_id": conversation.conversation_id,
        "notebook_id": conversation.notebook_id,
        "user_id": conversation.user_id,
        "conversation_title": conversation.conversation_title,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
        "messages": out_messages,
    }


@router.get("", response_model=list[ConversationOut])
def list_conversations(
    notebook_id: UUID | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(AIConversation).where(AIConversation.user_id == user.user_id)
    if notebook_id is not None:
        notebook_service.get_model(db, notebook_id, user.user_id)
        stmt = stmt.where(AIConversation.notebook_id == notebook_id)
    rows = db.scalars(stmt.order_by(AIConversation.updated_at.desc())).all()
    return [_serialize(db, row) for row in rows]


@router.post("", response_model=ConversationOut, status_code=201)
def create_conversation(data: ConversationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notebook_service.get_model(db, data.notebook_id, user.user_id)
    conversation = AIConversation(
        notebook_id=data.notebook_id,
        user_id=user.user_id,
        conversation_title=data.conversation_title or "Learning conversation",
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return _serialize(db, conversation)


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serialize(db, _get_conversation(db, conversation_id, user))


def _serialize_message(db: Session, msg: AIMessage) -> dict:
    refs = db.execute(
        select(AIMessageSource, NotebookSource.source_title)
        .join(NotebookSource, NotebookSource.source_id == AIMessageSource.source_id)
        .where(AIMessageSource.message_id == msg.message_id)
    ).all()
    details = ((msg.message_metadata or {}).get("source_details") or [])
    detail_map = {(str(d.get("source_id")), d.get("chunk_identifier")): d for d in details if isinstance(d, dict)}
    return {
        "message_id": msg.message_id,
        "conversation_id": msg.conversation_id,
        "role": msg.role,
        "message_type": msg.message_type,
        "message_content": msg.message_content,
        "message_metadata": msg.message_metadata,
        "created_at": msg.created_at,
        "sources": [
            {
                "source_reference_id": ref.source_reference_id,
                "message_id": ref.message_id,
                "source_id": ref.source_id,
                "chunk_identifier": ref.chunk_identifier,
                "page_number": ref.page_number,
                "relevance_score": float(ref.relevance_score) if ref.relevance_score is not None else None,
                "created_at": ref.created_at,
                "source_title": title,
                "excerpt": (detail_map.get((str(ref.source_id), ref.chunk_identifier)) or {}).get("excerpt"),
            }
            for ref, title in refs
        ],
    }


@router.post("/{conversation_id}/messages", response_model=MessageOut, status_code=201)
def send_message(
    conversation_id: UUID,
    data: MessageCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = _get_conversation(db, conversation_id, user)
    msg = get_rag_service().teach(db, conversation, user.user_id, data.content, data.intent)
    db.refresh(msg)
    return _serialize_message(db, msg)


@router.get("/{conversation_id}/messages/{message_id}/sources", response_model=list[MessageSourceOut])
def get_message_sources(
    conversation_id: UUID,
    message_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_conversation(db, conversation_id, user)
    rows = db.execute(
        select(AIMessageSource, NotebookSource.source_title)
        .join(AIMessage, AIMessage.message_id == AIMessageSource.message_id)
        .join(NotebookSource, NotebookSource.source_id == AIMessageSource.source_id)
        .where(AIMessageSource.message_id == message_id, AIMessage.conversation_id == conversation_id)
    ).all()
    if not rows:
        msg = db.get(AIMessage, message_id)
        if msg is None or msg.conversation_id != conversation_id:
            from fastapi import HTTPException

            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    # attach excerpts from message metadata when present
    msg = db.get(AIMessage, message_id)
    details = ((msg.message_metadata or {}).get("source_details") or []) if msg else []
    detail_map = {(str(d.get("source_id")), d.get("chunk_identifier")): d for d in details if isinstance(d, dict)}
    return [
        MessageSourceOut(
            source_reference_id=ref.source_reference_id,
            message_id=ref.message_id,
            source_id=ref.source_id,
            chunk_identifier=ref.chunk_identifier,
            page_number=ref.page_number,
            relevance_score=float(ref.relevance_score) if ref.relevance_score is not None else None,
            created_at=ref.created_at,
            source_title=title,
            excerpt=(detail_map.get((str(ref.source_id), ref.chunk_identifier)) or {}).get("excerpt"),
        )
        for ref, title in rows
    ]
