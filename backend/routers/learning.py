from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from backend.database import get_db
from backend.models import Attempt, Lesson
from backend.security import current_user
from services.preferences import validate

router = APIRouter()
SAMPLE = {"title": "The water cycle", "text": "The sun warms water in rivers and seas. The water turns into vapour and rises. High in the sky it cools and forms clouds. It then falls as rain."}
CORRECT_ANSWER = "Heat from the sun"
QUIZ = {"question": "What turns water into vapour?", "options": ["Cold wind", "Moonlight", "Heat from the sun"]}


class NewLesson(BaseModel):
    title: str
    text: str


class Answer(BaseModel):
    answer: str


@router.put("/preferences")
def save_preferences(data: dict = Body(...), user=Depends(current_user), db=Depends(get_db)):
    try:
        prefs = validate(data)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    user.preferences = prefs
    db.commit()
    return prefs


@router.get("/lesson")
def latest_lesson(user=Depends(current_user), db=Depends(get_db)):
    row = db.scalar(select(Lesson).where(Lesson.user_id == user.id).order_by(Lesson.id.desc()))
    return {"title": row.title, "text": row.text} if row else SAMPLE


@router.post("/lesson")
def add_lesson(data: NewLesson, user=Depends(current_user), db=Depends(get_db)):
    db.add(Lesson(user_id=user.id, **data.model_dump()))
    db.commit()
    return data


@router.get("/lessons")
def list_lessons(user=Depends(current_user), db=Depends(get_db)):
    rows = db.scalars(select(Lesson).where(Lesson.user_id == user.id).order_by(Lesson.id.desc())).all()
    return [{"id": row.id, "title": row.title} for row in rows]


@router.delete("/lessons/{lesson_id}")
def delete_lesson(lesson_id: int, user=Depends(current_user), db=Depends(get_db)):
    row = db.scalar(select(Lesson).where(Lesson.id == lesson_id, Lesson.user_id == user.id))
    if row is None:
        raise HTTPException(status_code=404, detail="That resource was not found.")
    db.delete(row)
    db.commit()
    return {"deleted": lesson_id}


@router.get("/quiz")
def quiz(user=Depends(current_user)):
    return QUIZ


@router.post("/quiz")
def check(data: Answer, user=Depends(current_user), db=Depends(get_db)):
    correct = data.answer == CORRECT_ANSWER
    db.add(Attempt(user_id=user.id, correct=correct))
    db.commit()
    return {"correct": correct}
