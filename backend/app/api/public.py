# app/api/public.py
# Публичные эндпоинты для учеников — доступ по уникальному токену ссылки, без JWT.
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.student import Student
from app.models.lesson import Lesson, LessonStatus
from app.models.user import User
from app.schemas.lesson import LessonOut
from app.schemas.schedule import PublicReschedule
from app.services.scheduler import propose_slots, validate_slot
from app.tasks.google_tasks import sync_lesson_to_google
from app.tasks.reminders import notify_lesson_rescheduled
from app.tasks.dispatch import safe_delay

router = APIRouter()


def _student_by_token(token: str, db: Session) -> Student:
    student = db.query(Student).filter(Student.reschedule_token == token).first()
    if not student:
        raise HTTPException(404, "Ссылка недействительна или устарела")
    return student


@router.get("/students/{token}")
def public_student(token: str, db: Session = Depends(get_db)):
    student = _student_by_token(token, db)
    teacher = db.query(User).filter(User.id == student.user_id).first()
    return {
        "first_name": student.first_name,
        "last_name": student.last_name,
        "subject": student.subject,
        "teacher_name": f"{teacher.first_name} {teacher.last_name}" if teacher else "",
    }


@router.get("/students/{token}/lessons", response_model=list[LessonOut])
def public_lessons(token: str, db: Session = Depends(get_db)):
    student = _student_by_token(token, db)
    return db.query(Lesson).filter(
        Lesson.student_id == student.id,
        Lesson.status == LessonStatus.scheduled,
        Lesson.scheduled_time >= datetime.now(),
    ).order_by(Lesson.scheduled_time).limit(30).all()


@router.get("/students/{token}/slots")
def public_slots(token: str, lesson_id: str, db: Session = Depends(get_db)):
    student = _student_by_token(token, db)
    lesson = db.query(Lesson).filter(
        Lesson.id == lesson_id, Lesson.student_id == student.id).first()
    if not lesson:
        raise HTTPException(404, "Занятие не найдено")
    teacher = db.query(User).filter(User.id == student.user_id).first()
    slots = propose_slots(teacher, student, db, lesson)
    return [s.isoformat() for s in slots]


@router.post("/reschedule", response_model=LessonOut)
def public_reschedule(data: PublicReschedule, db: Session = Depends(get_db)):
    student = _student_by_token(data.token, db)
    lesson = db.query(Lesson).filter(
        Lesson.id == data.lesson_id, Lesson.student_id == student.id).first()
    if not lesson:
        raise HTTPException(404, "Занятие не найдено")
    if lesson.status != LessonStatus.scheduled:
        raise HTTPException(400, "Можно переносить только запланированные занятия")
    if data.new_time <= datetime.now():
        raise HTTPException(400, "Нельзя перенести занятие в прошлое")

    teacher = db.query(User).filter(User.id == student.user_id).first()

    # Правила защиты от хаоса (настраиваются преподавателем в профиле)
    min_hours = teacher.reschedule_min_notice_hours if teacher else 24
    if min_hours:
        hours_left = (lesson.scheduled_time - datetime.now()).total_seconds() / 3600
        if hours_left < min_hours:
            raise HTTPException(
                400,
                f"Поздно для самостоятельного переноса: до занятия меньше {min_hours} ч. "
                "Напишите преподавателю лично.")
    max_per_month = teacher.reschedule_max_per_month if teacher else 4
    if max_per_month:
        month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        moved_this_month = db.query(Lesson).filter(
            Lesson.student_id == student.id,
            Lesson.rescheduled_at >= month_start,
        ).count()
        if moved_this_month >= max_per_month:
            raise HTTPException(
                400,
                f"Исчерпан лимит самостоятельных переносов на этот месяц "
                f"({max_per_month}). Напишите преподавателю лично.")

    if not validate_slot(teacher, student, db, data.new_time,
                         lesson.duration_minutes, exclude_lesson_id=lesson.id):
        raise HTTPException(400, "Выбранное время не подходит (вне окон или занято)")

    old_time = lesson.scheduled_time.strftime("%d.%m.%Y %H:%M")
    lesson.scheduled_time = data.new_time.replace(tzinfo=None)
    lesson.rescheduled_at = datetime.now()
    lesson.notified = False  # после переноса напоминание должно прийти заново
    db.commit()
    db.refresh(lesson)

    safe_delay(sync_lesson_to_google, str(teacher.id), str(lesson.id))
    safe_delay(notify_lesson_rescheduled, str(teacher.id), str(lesson.id), old_time)
    return lesson
