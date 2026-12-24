from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.activity import ActivityQuestion, QuestionOption
from backend.app.models.submission import ActivityAttempt, QuestionResponse, ResponseSelectedOption
from backend.app.schemas.submission import ResponseSave
from backend.app.services.llm_service import LLMService


def get_question(db: Session, question_id: UUID) -> ActivityQuestion:
    question = db.get(ActivityQuestion, question_id)
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    return question


def save_response(db: Session, attempt: ActivityAttempt, data: ResponseSave) -> QuestionResponse:
    question = get_question(db, data.question_id)
    if question.activity_id != attempt.activity_id:
        raise HTTPException(status_code=422, detail="Question does not belong to this activity")
    resp = db.scalar(
        select(QuestionResponse).where(
            QuestionResponse.attempt_id == attempt.attempt_id,
            QuestionResponse.question_id == data.question_id,
        )
    )
    if resp is None:
        resp = QuestionResponse(attempt_id=attempt.attempt_id, question_id=data.question_id)
        db.add(resp)
        db.flush()

    if question.question_type == "mcq":
        option_ids = list(dict.fromkeys(data.selected_option_ids))
        if option_ids:
            valid = db.scalars(
                select(QuestionOption.option_id).where(
                    QuestionOption.question_id == question.question_id,
                    QuestionOption.option_id.in_(option_ids),
                )
            ).all()
            if set(valid) != set(option_ids):
                raise HTTPException(
                    status_code=422,
                    detail="Selected options must belong to this question",
                )
        db.query(ResponseSelectedOption).filter(ResponseSelectedOption.response_id == resp.response_id).delete()
        for option_id in option_ids:
            db.add(ResponseSelectedOption(
                response_id=resp.response_id,
                question_id=question.question_id,
                option_id=option_id,
            ))
    else:
        resp.answer_text = data.answer_text
    db.commit()
    db.refresh(resp)
    return resp


def evaluate_response(
    db: Session,
    resp: QuestionResponse,
    question: ActivityQuestion,
    ai_evaluate: bool = False,
    llm: LLMService | None = None,
) -> None:
    marks = Decimal(str(question.marks or Decimal("1.00")))
    if question.question_type == "mcq":
        correct_ids = set(db.scalars(
            select(QuestionOption.option_id).where(
                QuestionOption.question_id == question.question_id,
                QuestionOption.is_correct.is_(True),
            )
        ).all())
        selected_ids = set(db.scalars(
            select(ResponseSelectedOption.option_id).where(
                ResponseSelectedOption.response_id == resp.response_id
            )
        ).all())
        is_correct = bool(correct_ids) and correct_ids == selected_ids
        resp.marks_awarded = marks if is_correct else Decimal("0.00")
        resp.feedback = "Correct." if is_correct else f"Not quite. {question.explanation or 'Review the correct answer.'}"
    else:
        answer = (resp.answer_text or "").strip()
        if not answer:
            resp.marks_awarded = Decimal("0.00")
            resp.feedback = "No answer provided."
        elif ai_evaluate:
            service = llm or LLMService()
            awarded, feedback = service.evaluate_descriptive(
                question.question_text, question.expected_answer, answer, float(marks)
            )
            resp.marks_awarded = Decimal(str(awarded))
            resp.feedback = feedback
        elif question.expected_answer:
            resp.marks_awarded = Decimal("0.00")
            resp.feedback = "Saved for manual review."
        else:
            resp.marks_awarded = marks
            resp.feedback = "Answer recorded."


def submit_attempt(
    db: Session,
    attempt: ActivityAttempt,
    responses: list[ResponseSave] | None = None,
    ai_evaluate_descriptive: bool = False,
) -> ActivityAttempt:
    for item in responses or []:
        save_response(db, attempt, item)
    saved = db.scalars(
        select(QuestionResponse).where(QuestionResponse.attempt_id == attempt.attempt_id)
    ).all()
    total = Decimal("0.00")
    for resp in saved:
        question = get_question(db, resp.question_id)
        evaluate_response(db, resp, question, ai_evaluate=ai_evaluate_descriptive)
        total += Decimal(str(resp.marks_awarded or Decimal("0.00")))
    attempt.obtained_marks = total
    attempt.submitted_at = datetime.now(timezone.utc)
    attempt.attempt_status = "evaluated"
    db.commit()
    db.refresh(attempt)
    return attempt
