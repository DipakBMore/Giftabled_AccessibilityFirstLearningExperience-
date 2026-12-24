from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.activity import Activity
from backend.app.models.submission import ActivityAttempt, QuestionResponse, ResponseSelectedOption
from backend.app.models.user import User
from backend.app.schemas.submission import AttemptOut, AttemptSubmit, ResponseOut, ResponseSave
from backend.app.services import evaluation_service

router = APIRouter(tags=["submissions"])


def _accessible_activity(db: Session, activity_id: UUID, user: User) -> Activity:
    activity = db.get(Activity, activity_id)
    if activity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
    if activity.user_id != user.user_id and (activity.visibility != "public" or activity.status != "published"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
    return activity


def _get_attempt(db: Session, attempt_id: UUID, user: User) -> ActivityAttempt:
    attempt = db.get(ActivityAttempt, attempt_id)
    if attempt is None or attempt.user_id != user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attempt not found")
    return attempt


def _serialize_attempt(db: Session, attempt: ActivityAttempt) -> dict:
    responses = db.scalars(
        select(QuestionResponse).where(QuestionResponse.attempt_id == attempt.attempt_id)
    ).all()
    out = []
    for resp in responses:
        selections = db.scalars(
            select(ResponseSelectedOption).where(ResponseSelectedOption.response_id == resp.response_id)
        ).all()
        out.append({
            "response_id": resp.response_id,
            "attempt_id": resp.attempt_id,
            "question_id": resp.question_id,
            "answer_text": resp.answer_text,
            "marks_awarded": resp.marks_awarded,
            "feedback": resp.feedback,
            "selected_options": [
                {
                    "id": sel.id,
                    "response_id": sel.response_id,
                    "question_id": sel.question_id,
                    "option_id": sel.option_id,
                }
                for sel in selections
            ],
        })
    return {
        "attempt_id": attempt.attempt_id,
        "activity_id": attempt.activity_id,
        "user_id": attempt.user_id,
        "attempt_number": attempt.attempt_number,
        "started_at": attempt.started_at,
        "submitted_at": attempt.submitted_at,
        "attempt_status": attempt.attempt_status,
        "obtained_marks": attempt.obtained_marks,
        "responses": out,
    }


@router.post("/activities/{activity_id}/attempts", response_model=AttemptOut, status_code=201)
def start_attempt(activity_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _accessible_activity(db, activity_id, user)
    count = db.scalar(
        select(func.count(ActivityAttempt.attempt_id)).where(
            ActivityAttempt.activity_id == activity_id, ActivityAttempt.user_id == user.user_id
        )
    ) or 0
    attempt = ActivityAttempt(
        activity_id=activity_id,
        user_id=user.user_id,
        attempt_number=count + 1,
        attempt_status="in_progress",
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return _serialize_attempt(db, attempt)


@router.get("/activities/{activity_id}/attempts", response_model=list[AttemptOut])
def list_my_attempts(activity_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _accessible_activity(db, activity_id, user)
    rows = db.scalars(
        select(ActivityAttempt)
        .where(ActivityAttempt.activity_id == activity_id, ActivityAttempt.user_id == user.user_id)
        .order_by(ActivityAttempt.attempt_number.desc())
    ).all()
    return [_serialize_attempt(db, row) for row in rows]


@router.get("/attempts/{attempt_id}", response_model=AttemptOut)
def get_attempt(attempt_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serialize_attempt(db, _get_attempt(db, attempt_id, user))


@router.post("/attempts/{attempt_id}/responses", response_model=ResponseOut)
def save_response(
    attempt_id: UUID, data: ResponseSave, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    attempt = _get_attempt(db, attempt_id, user)
    if attempt.attempt_status != "in_progress":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This attempt has already been submitted")
    response = evaluation_service.save_response(db, attempt, data)
    selections = db.scalars(
        select(ResponseSelectedOption).where(ResponseSelectedOption.response_id == response.response_id)
    ).all()
    return {
        "response_id": response.response_id,
        "attempt_id": response.attempt_id,
        "question_id": response.question_id,
        "answer_text": response.answer_text,
        "marks_awarded": response.marks_awarded,
        "feedback": response.feedback,
        "selected_options": [
            {
                "id": sel.id,
                "response_id": sel.response_id,
                "question_id": sel.question_id,
                "option_id": sel.option_id,
            }
            for sel in selections
        ],
    }


@router.post("/attempts/{attempt_id}/submit", response_model=AttemptOut)
def submit_attempt(
    attempt_id: UUID, data: AttemptSubmit, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    attempt = _get_attempt(db, attempt_id, user)
    if attempt.attempt_status != "in_progress":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This attempt has already been submitted")
    attempt = evaluation_service.submit_attempt(
        db, attempt, data.responses, ai_evaluate_descriptive=data.ai_evaluate_descriptive
    )
    return _serialize_attempt(db, attempt)


@router.get("/attempts/{attempt_id}/result", response_model=AttemptOut)
def get_result(attempt_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attempt = _get_attempt(db, attempt_id, user)
    if attempt.attempt_status == "in_progress":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attempt is still in progress")
    return _serialize_attempt(db, attempt)
