# app/api/stats.py
# Статистика: по ученикам и по предметам (занятия, часы, прогресс тем).
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.lesson import Lesson, LessonStatus
from app.models.student import Student
from app.models.topic import StudentTopic
from app.utils.security import get_current_user
from app.models.user import User

router = APIRouter()

CONDUCTED = (LessonStatus.conducted,)
CANCELLED = (LessonStatus.cancelled_teacher, LessonStatus.cancelled_student, LessonStatus.missed_teacher)


def _student_stats(db: Session, student: Student) -> dict:
    lessons = db.query(Lesson).filter(Lesson.student_id == student.id).all()
    total = len(lessons)
    conducted = sum(1 for l in lessons if l.status in CONDUCTED)
    upcoming = sum(1 for l in lessons if l.status == LessonStatus.scheduled and l.scheduled_time)
    cancelled = sum(1 for l in lessons if l.status in CANCELLED)
    minutes = sum(l.duration_minutes or 0 for l in lessons if l.status in CONDUCTED)
    topics = db.query(StudentTopic).filter(StudentTopic.student_id == student.id).all()
    done_topics = sum(1 for t in topics if t.done)
    price = student.price or 0
    unpaid_conducted = sum(1 for l in lessons
                           if l.status in CONDUCTED and not l.paid)
    return {
        "student_id": str(student.id),
        "name": f"{student.first_name} {student.last_name or ''}".strip(),
        "subject": student.subject or "",
        "grade": student.grade,
        "price": price,
        "lessons_total": total,
        "lessons_conducted": conducted,
        "lessons_upcoming": upcoming,
        "lessons_cancelled": cancelled,
        "minutes_conducted": minutes,
        "earned": price * conducted,
        "debt": price * unpaid_conducted,
        "topics_total": len(topics),
        "topics_done": done_topics,
    }


@router.get("/")
def stats_overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    students = db.query(Student).filter(Student.user_id == user.id).all()
    per_student = [_student_stats(db, s) for s in students]

    by_subject: dict[str, dict] = defaultdict(lambda: {
        "subject": "", "students": 0, "lessons_total": 0, "lessons_conducted": 0,
        "lessons_upcoming": 0, "minutes_conducted": 0,
        "topics_total": 0, "topics_done": 0, "earned": 0, "debt": 0,
    })
    for row in per_student:
        agg = by_subject[row["subject"]]
        agg["subject"] = row["subject"]
        agg["students"] += 1
        for k in ("lessons_total", "lessons_conducted", "lessons_upcoming",
                  "minutes_conducted", "topics_total", "topics_done", "earned", "debt"):
            agg[k] += row[k]

    return {
        "per_student": per_student,
        "per_subject": sorted(by_subject.values(), key=lambda x: x["subject"]),
    }
