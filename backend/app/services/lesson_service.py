# app/services/lesson_service.py
from sqlalchemy.orm import Session
from app.models.lesson import Lesson, LessonStatus, HomeworkStatus
from app.models.student import Student
from app.schemas.lesson import LessonCreate
from app.tasks.google_tasks import sync_lesson_to_google
from app.tasks.dispatch import safe_delay
from datetime import timedelta
from dateutil.rrule import rrulestr

def create_lesson(user_id: str, data: LessonCreate, db: Session):
    student = db.query(Student).filter(Student.id == data.student_id, Student.user_id == user_id).first()
    if not student:
        raise ValueError("Student not found")
    
    if data.recurrence_rule:
        # разворачиваем RRULE в конкретные даты
        rule = rrulestr(data.recurrence_rule, dtstart=data.scheduled_time)
        dates = list(rule)
        total = len(dates)
        lessons = []
        for i, dt in enumerate(dates):
            lesson = Lesson(
                student_id=data.student_id,
                user_id=user_id,
                scheduled_time=dt,
                duration_minutes=data.duration_minutes,
                recurrence_index=i+1,
                recurrence_total=total
            )
            db.add(lesson)
            lessons.append(lesson)
        db.commit()
        for l in lessons:
            db.refresh(l)
            safe_delay(sync_lesson_to_google, str(user_id), str(l.id))
        return lessons
    else:
        lesson = Lesson(
            student_id=data.student_id,
            user_id=user_id,
            scheduled_time=data.scheduled_time,
            duration_minutes=data.duration_minutes
        )
        db.add(lesson)
        db.commit()
        db.refresh(lesson)
        safe_delay(sync_lesson_to_google, user_id, str(lesson.id))
        return [lesson]

def update_lesson_status(lesson: Lesson, action: str, db: Session):
    if action == "conducted":
        lesson.status = LessonStatus.conducted
        lesson.homework_status = HomeworkStatus.none
    elif action == "homework":
        if lesson.status == LessonStatus.conducted and lesson.homework_status == HomeworkStatus.none:
            lesson.homework_status = HomeworkStatus.assigned
    elif action == "completed":
        if lesson.homework_status == HomeworkStatus.assigned:
            lesson.homework_status = HomeworkStatus.done
    elif action == "miss_teacher":
        lesson.status = LessonStatus.missed_teacher
    elif action == "cancel_student":
        lesson.status = LessonStatus.cancelled_student
    elif action == "cancel_teacher":
        lesson.status = LessonStatus.cancelled_teacher
    else:
        raise ValueError("Unknown action")
    db.commit()
    
    # Синхронизация с Google, если урок проведён или отменён
    if lesson.status in (LessonStatus.conducted, LessonStatus.missed_teacher,
                         LessonStatus.cancelled_student, LessonStatus.cancelled_teacher):
        safe_delay(sync_lesson_to_google, str(lesson.user_id), str(lesson.id))