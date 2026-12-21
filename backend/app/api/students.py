# app/api/students.py
import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.student import Student
from app.models.topic import StudentTopic
from app.schemas.student import StudentCreate, StudentOut
from app.schemas.topic import TopicOut, TopicCreate, TopicPatch
from app.utils.security import get_current_user
from app.models.user import User
from app.data.topics import seed_topics, exam_for_grade

router = APIRouter()

def _get_owned(student_id: str, db: Session, user: User) -> Student:
    student = db.query(Student).filter(Student.id == student_id, Student.user_id == user.id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    return student

def _seed_if_empty(db: Session, student: Student):
    """Если у карточки есть класс и предмет, а тем ещё нет — создаём чек-лист ЕГЭ/ОГЭ."""
    has = db.query(StudentTopic).filter(StudentTopic.student_id == student.id).count()
    if has or not student.grade:
        return
    for i, t in enumerate(seed_topics(student.grade, student.subject or "")):
        db.add(StudentTopic(student_id=student.id, name=t["name"], source=t["source"], sort=i))

@router.get("/", response_model=list[StudentOut])
def list_students(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Student).filter(Student.user_id == user.id).all()

@router.post("/", response_model=StudentOut)
def create_student(data: StudentCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    student = Student(**data.dict(), user_id=user.id)
    db.add(student)
    db.flush()
    _seed_if_empty(db, student)
    db.commit()
    db.refresh(student)
    return student

@router.get("/{student_id}", response_model=StudentOut)
def get_student(student_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get_owned(student_id, db, user)

@router.put("/{student_id}", response_model=StudentOut)
def update_student(student_id: str, data: StudentCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    student = _get_owned(student_id, db, user)
    for key, value in data.dict().items():
        setattr(student, key, value)
    _seed_if_empty(db, student)
    db.commit()
    db.refresh(student)
    return student

@router.post("/{student_id}/reschedule-link")
def reschedule_link(student_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Генерирует (или перевыпускает) токен публичной ссылки, по которой ученик может переносить занятия."""
    student = _get_owned(student_id, db, user)
    student.reschedule_token = secrets.token_urlsafe(24)
    db.commit()
    return {"token": student.reschedule_token, "path": f"/reschedule/{student.reschedule_token}"}

@router.delete("/{student_id}")
def delete_student(student_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    student = _get_owned(student_id, db, user)
    db.delete(student)
    db.commit()
    return {"status": "deleted"}

# --- Темы ЕГЭ/ОГЭ ---

@router.get("/{student_id}/topics", response_model=list[TopicOut])
def list_topics(student_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _get_owned(student_id, db, user)
    return db.query(StudentTopic).filter(StudentTopic.student_id == student_id)\
        .order_by(StudentTopic.sort, StudentTopic.name).all()

@router.post("/{student_id}/topics", response_model=TopicOut)
def add_topic(student_id: str, data: TopicCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    student = _get_owned(student_id, db, user)
    max_sort = db.query(StudentTopic).filter(StudentTopic.student_id == student.id).count()
    topic = StudentTopic(student_id=student.id, name=data.name.strip(), source=data.source or "custom", sort=max_sort)
    if not topic.name:
        raise HTTPException(400, "Пустая тема")
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic

@router.patch("/{student_id}/topics/{topic_id}", response_model=TopicOut)
def patch_topic(student_id: str, topic_id: str, data: TopicPatch,
                db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _get_owned(student_id, db, user)
    topic = db.query(StudentTopic).filter(StudentTopic.id == topic_id, StudentTopic.student_id == student_id).first()
    if not topic:
        raise HTTPException(404, "Topic not found")
    if data.done is not None:
        topic.done = data.done
    if data.name is not None and data.name.strip():
        topic.name = data.name.strip()
    db.commit()
    db.refresh(topic)
    return topic

@router.delete("/{student_id}/topics/{topic_id}")
def delete_topic(student_id: str, topic_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _get_owned(student_id, db, user)
    topic = db.query(StudentTopic).filter(StudentTopic.id == topic_id, StudentTopic.student_id == student_id).first()
    if not topic:
        raise HTTPException(404, "Topic not found")
    db.delete(topic)
    db.commit()
    return {"status": "deleted"}

@router.post("/{student_id}/topics/seed")
def reseed_topics(student_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Пересоздаёт чек-лист по кодификатору (текущие отметки прогресса сбрасываются)."""
    student = _get_owned(student_id, db, user)
    db.query(StudentTopic).filter(StudentTopic.student_id == student.id).delete()
    exam = exam_for_grade(student.grade)
    seeded = 0
    for i, t in enumerate(seed_topics(student.grade, student.subject or "")):
        db.add(StudentTopic(student_id=student.id, name=t["name"], source=t["source"], sort=i))
        seeded += 1
    db.commit()
    exam_label = {"ege": "ЕГЭ", "oge": "ОГЭ"}.get(exam) if exam else None
    return {"seeded": seeded, "exam": exam_label}
