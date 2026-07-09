from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.lesson import Lesson, LessonStatus
from app.schemas.lesson import LessonCreate, LessonOut, LessonStatusUpdate, BulkLessonUpdate
from app.services.lesson_service import create_lesson, update_lesson_status
from app.utils.security import get_current_user  # depends
import uuid

router = APIRouter()

@router.get("/", response_model=list[LessonOut])
def list_lessons(start: str = None, end: str = None, db: Session = Depends(get_db), user = Depends(get_current_user)):
    query = db.query(Lesson).filter(Lesson.user_id == user.id)
    if start:
        query = query.filter(Lesson.scheduled_time >= start)
    if end:
        query = query.filter(Lesson.scheduled_time <= end)
    return query.order_by(Lesson.scheduled_time).all()

@router.post("/", response_model=list[LessonOut])
def create_lessons(data: LessonCreate, db: Session = Depends(get_db), user = Depends(get_current_user)):
    return create_lesson(str(user.id), data, db)

@router.patch("/{lesson_id}/status", response_model=LessonOut)
def update_status(lesson_id: str, data: LessonStatusUpdate, db: Session = Depends(get_db), user = Depends(get_current_user)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id, Lesson.user_id == user.id).first()
    if not lesson:
        raise HTTPException(404, "Lesson not found")
    update_lesson_status(lesson, data.action, db)
    db.refresh(lesson)
    return lesson

@router.patch("/bulk")
def bulk_update(data: BulkLessonUpdate, db: Session = Depends(get_db), user = Depends(get_current_user)):
    lessons = db.query(Lesson).filter(Lesson.id.in_(data.lesson_ids), Lesson.user_id == user.id).all()
    if len(lessons) != len(data.lesson_ids):
        raise HTTPException(404, "Some lessons not found")
    for lesson in lessons:
        update_lesson_status(lesson, data.action, db)
    return {"updated": len(lessons)}