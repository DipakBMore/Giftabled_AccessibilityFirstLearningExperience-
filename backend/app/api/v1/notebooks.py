from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.notebook import NotebookCreate, NotebookOut, NotebookUpdate
from backend.app.services import get_rag_service, notebook_service

router = APIRouter(prefix="/notebooks", tags=["notebooks"])


@router.get("", response_model=list[NotebookOut])
def list_notebooks(
    own_only: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return notebook_service.list_notebooks(db, user.user_id, include_public=not own_only)


@router.post("", response_model=NotebookOut, status_code=201)
def create_notebook(data: NotebookCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return notebook_service.create(db, user.user_id, data)


@router.get("/{notebook_id}", response_model=NotebookOut)
def get_notebook(notebook_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return notebook_service.get(db, notebook_id, user.user_id)


@router.put("/{notebook_id}", response_model=NotebookOut)
def update_notebook(
    notebook_id: UUID, data: NotebookUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return notebook_service.update(db, notebook_id, user.user_id, data)


@router.delete("/{notebook_id}", status_code=204)
def delete_notebook(notebook_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notebook_service.delete(db, notebook_id, user.user_id, get_rag_service())
