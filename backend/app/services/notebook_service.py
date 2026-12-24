from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models.notebook import Notebook
from backend.app.models.notebook_source import NotebookSource
from backend.app.schemas.notebook import NotebookCreate, NotebookUpdate
from backend.app.services.rag_service import RAGService, can_access_notebook


def _serialize(db: Session, notebook: Notebook) -> dict:
    count = db.scalar(
        select(func.count(NotebookSource.source_id)).where(NotebookSource.notebook_id == notebook.notebook_id)
    )
    return {
        "notebook_id": notebook.notebook_id,
        "user_id": notebook.user_id,
        "notebook_title": notebook.notebook_title,
        "description": notebook.description,
        "visibility": notebook.visibility,
        "status": notebook.status,
        "created_at": notebook.created_at,
        "updated_at": notebook.updated_at,
        "source_count": count or 0,
    }


def create(db: Session, user_id: UUID, data: NotebookCreate) -> dict:
    notebook = Notebook(
        user_id=user_id,
        notebook_title=data.notebook_title.strip(),
        description=data.description,
        visibility=data.visibility,
    )
    db.add(notebook)
    db.commit()
    db.refresh(notebook)
    return _serialize(db, notebook)


def list_notebooks(db: Session, user_id: UUID, include_public: bool = True) -> list[dict]:
    stmt = select(Notebook)
    if include_public:
        stmt = stmt.where((Notebook.user_id == user_id) | (Notebook.visibility == "public"))
    else:
        stmt = stmt.where(Notebook.user_id == user_id)
    notebooks = db.scalars(stmt.order_by(Notebook.updated_at.desc())).all()
    return [_serialize(db, n) for n in notebooks]


def get(db: Session, notebook_id: UUID, user_id: UUID) -> dict:
    notebook = db.get(Notebook, notebook_id)
    if notebook is None or not can_access_notebook(notebook, user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notebook not found")
    return _serialize(db, notebook)


def get_model(db: Session, notebook_id: UUID, user_id: UUID, require_owner: bool = False) -> Notebook:
    notebook = db.get(Notebook, notebook_id)
    if notebook is None or (require_owner and notebook.user_id != user_id) or not can_access_notebook(notebook, user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notebook not found")
    return notebook


def update(db: Session, notebook_id: UUID, user_id: UUID, data: NotebookUpdate) -> dict:
    notebook = get_model(db, notebook_id, user_id, require_owner=True)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(notebook, key, value)
    db.commit()
    db.refresh(notebook)
    return _serialize(db, notebook)


def delete(db: Session, notebook_id: UUID, user_id: UUID, rag: RAGService) -> None:
    notebook = get_model(db, notebook_id, user_id, require_owner=True)
    rag.remove_notebook(notebook_id)
    db.delete(notebook)
    db.commit()
