from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.activity import Activity, ActivityQuestion, QuestionOption
from backend.app.models.notebook import Notebook
from backend.app.models.user import User
from backend.app.schemas.activity import (
    ActivityCreate,
    ActivityOut,
    ActivityPublicOut,
    ActivityUpdate,
    OptionCreate,
    OptionOut,
    OptionUpdate,
    QuestionCreate,
    QuestionOut,
    QuestionPublicOut,
    QuestionUpdate,
)
from backend.app.services.notebook_service import get_model as get_notebook

router = APIRouter(tags=["activities"])


def _get_activity(db: Session, activity_id: UUID) -> Activity:
    activity = db.get(Activity, activity_id)
    if activity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
    return activity


def _owner(db: Session, activity_id: UUID, user: User) -> Activity:
    activity = _get_activity(db, activity_id)
    if activity.user_id != user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
    return activity


def _owner_question(db: Session, question_id: UUID, user: User) -> ActivityQuestion:
    question = db.get(ActivityQuestion, question_id)
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    _owner(db, question.activity_id, user)
    return question


def _public_view(db: Session, activity: Activity) -> dict:
    payload = ActivityPublicOut.model_validate(activity).model_dump()
    notebook = db.get(Notebook, activity.notebook_id) if activity.notebook_id else None
    if notebook and notebook.visibility == "private":
        payload["notebook_id"] = None
    return payload


@router.get("/activities", response_model=list[ActivityPublicOut])
def list_activities(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Activity)
        .where(
            (Activity.user_id == user.user_id)
            | ((Activity.visibility == "public") & (Activity.status == "published"))
        )
        .order_by(Activity.updated_at.desc())
    ).all()
    return [
        ActivityOut.model_validate(row).model_dump() if row.user_id == user.user_id else _public_view(db, row)
        for row in rows
    ]


@router.post("/activities", response_model=ActivityOut, status_code=201)
def create_activity(data: ActivityCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if data.notebook_id is not None:
        get_notebook(db, data.notebook_id, user.user_id, require_owner=True)
    activity = Activity(user_id=user.user_id, **data.model_dump())
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return ActivityOut.model_validate(activity)


@router.get("/activities/{activity_id}")
def get_activity(activity_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    activity = _get_activity(db, activity_id)
    if activity.user_id == user.user_id:
        return ActivityOut.model_validate(activity)
    if activity.visibility != "public" or activity.status != "published":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
    return _public_view(db, activity)


@router.put("/activities/{activity_id}", response_model=ActivityOut)
def update_activity(
    activity_id: UUID, data: ActivityUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    activity = _owner(db, activity_id, user)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(activity, key, value)
    db.commit()
    db.refresh(activity)
    return ActivityOut.model_validate(activity)


@router.delete("/activities/{activity_id}", status_code=204)
def delete_activity(activity_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_owner(db, activity_id, user))
    db.commit()


@router.post("/activities/{activity_id}/publish", response_model=ActivityOut)
def publish_activity(activity_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    activity = _owner(db, activity_id, user)
    activity.status = "published"
    db.commit()
    db.refresh(activity)
    return ActivityOut.model_validate(activity)


@router.post("/activities/{activity_id}/archive", response_model=ActivityOut)
def archive_activity(activity_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    activity = _owner(db, activity_id, user)
    activity.status = "archived"
    db.commit()
    db.refresh(activity)
    return ActivityOut.model_validate(activity)


@router.post("/activities/{activity_id}/questions", response_model=QuestionOut, status_code=201)
def add_question(
    activity_id: UUID, data: QuestionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    _owner(db, activity_id, user)
    question = ActivityQuestion(activity_id=activity_id, **data.model_dump())
    db.add(question)
    db.commit()
    db.refresh(question)
    return QuestionOut.model_validate(question)


@router.put("/questions/{question_id}", response_model=QuestionOut)
def update_question(
    question_id: UUID, data: QuestionUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    question = _owner_question(db, question_id, user)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(question, key, value)
    db.commit()
    db.refresh(question)
    return QuestionOut.model_validate(question)


@router.delete("/questions/{question_id}", status_code=204)
def delete_question(question_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_owner_question(db, question_id, user))
    db.commit()


@router.post("/questions/{question_id}/options", response_model=OptionOut, status_code=201)
def add_option(
    question_id: UUID, data: OptionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    question = _owner_question(db, question_id, user)
    if question.question_type != "mcq":
        raise HTTPException(
            status_code=422,
            detail="Options can only be added to MCQ questions",
        )
    if data.is_correct:
        db.query(QuestionOption).filter(QuestionOption.question_id == question_id).update({"is_correct": False})
    option = QuestionOption(question_id=question_id, **data.model_dump())
    db.add(option)
    db.commit()
    db.refresh(option)
    return OptionOut.model_validate(option)


@router.put("/options/{option_id}", response_model=OptionOut)
def update_option(
    option_id: UUID, data: OptionUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    option = db.get(QuestionOption, option_id)
    if option is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Option not found")
    _owner_question(db, option.question_id, user)
    if data.is_correct is True:
        db.query(QuestionOption).filter(QuestionOption.question_id == option.question_id).update({"is_correct": False})
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(option, key, value)
    db.commit()
    db.refresh(option)
    return OptionOut.model_validate(option)


@router.delete("/options/{option_id}", status_code=204)
def delete_option(option_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    option = db.get(QuestionOption, option_id)
    if option is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Option not found")
    _owner_question(db, option.question_id, user)
    db.delete(option)
    db.commit()
