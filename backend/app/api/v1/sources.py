from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.source import SourceOut, TextSourceCreate, UrlSourceCreate
from backend.app.services import get_rag_service, source_service
from backend.app.utils.file_handler import remove_file, save_upload

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("/notebook/{notebook_id}", response_model=list[SourceOut])
def list_sources(notebook_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return source_service.list_sources(db, notebook_id, user.user_id)


@router.post("/text", response_model=SourceOut, status_code=201)
def add_text(data: TextSourceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return source_service.add_text(db, user.user_id, data, get_rag_service())


@router.post("/url", response_model=SourceOut, status_code=201)
def add_url(data: UrlSourceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return source_service.add_url(db, user.user_id, data, get_rag_service())


@router.post("/upload", response_model=SourceOut, status_code=201)
def upload_document(
    notebook_id: UUID = Form(...),
    source_title: str | None = Form(default=None),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        path, name, size, ext = save_upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    try:
        return source_service.add_document(
            db, user.user_id, notebook_id, path, name, size, ext, source_title, get_rag_service()
        )
    except Exception:
        remove_file(path)
        raise


@router.get("/{source_id}", response_model=SourceOut)
def get_source(source_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return source_service.get(db, source_id, user.user_id)


@router.post("/{source_id}/reprocess", response_model=SourceOut)
def reprocess_source(source_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return source_service.reprocess(db, source_id, user.user_id, get_rag_service())


@router.delete("/{source_id}", status_code=204)
def delete_source(source_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    source_service.delete(db, source_id, user.user_id, get_rag_service())
