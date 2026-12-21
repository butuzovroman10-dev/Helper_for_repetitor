# app/api/schedule.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.student import Student
from app.models.user import User
from app.schemas.schedule import ScheduleGenerate
from app.schemas.lesson import LessonOut
from app.services.scheduler import generate_schedule
from app.tasks.reminders import notify_schedule_generated
from app.tasks.dispatch import safe_delay
from app.utils.security import get_current_user

router = APIRouter()


@router.post("/generate", response_model=list[LessonOut])
def generate(data: ScheduleGenerate, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    student = db.query(Student).filter(
        Student.id == data.student_id, Student.user_id == user.id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    try:
        lessons = generate_schedule(
            user, student, db,
            weeks=data.weeks,
            lessons_per_week=data.lessons_per_week,
            duration_minutes=data.duration_minutes,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    name = f"{student.first_name} {student.last_name or ''}".strip()
    safe_delay(notify_schedule_generated,
               str(user.id), name, len(lessons),
               lessons[0].scheduled_time.strftime("%d.%m.%Y %H:%M"))
    return lessons
