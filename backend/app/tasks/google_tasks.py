# app/tasks/google_tasks.py
from app.tasks.celery_app import celery_app
from app.database import SessionLocal
from app.models.lesson import Lesson
from app.models.user import User
from app.services.google_calendar import create_event
from app.services.google_sheets import append_to_sheet

@celery_app.task
def sync_lesson_to_google(user_id: str, lesson_id: str):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
        if user and lesson:
            create_event(user, lesson, db)
            # Если урок проведён или отменён — записываем в таблицу
            if lesson.status and lesson.status.value in ('conducted', 'missed_teacher', 'cancelled_student', 'cancelled_teacher'):
                append_to_sheet(user, lesson, db)
    finally:
        db.close()