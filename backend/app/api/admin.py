# app/api/admin.py
# Админ-панель: обзор платформы, управление пользователями.
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.user import User
from app.models.student import Student
from app.models.lesson import Lesson, LessonStatus
from app.models.topic import StudentTopic
from app.models.availability import AvailabilityWindow
from app.utils.security import get_current_user, require_admin

router = APIRouter()


def delete_user_data(db: Session, user_id) -> None:
    """Полное удаление пользователя и всех его данных (152-ФЗ: право на удаление)."""
    student_ids = [s.id for s in db.query(Student).filter(Student.user_id == user_id).all()]
    if student_ids:
        db.query(StudentTopic).filter(StudentTopic.student_id.in_(student_ids)).delete(synchronize_session=False)
        db.query(AvailabilityWindow).filter(AvailabilityWindow.student_id.in_(student_ids)).delete(synchronize_session=False)
        db.query(Lesson).filter(Lesson.student_id.in_(student_ids)).delete(synchronize_session=False)
        db.query(Student).filter(Student.id.in_(student_ids)).delete(synchronize_session=False)
    db.query(Lesson).filter(Lesson.user_id == user_id).delete(synchronize_session=False)
    db.query(AvailabilityWindow).filter(AvailabilityWindow.user_id == user_id).delete(synchronize_session=False)
    # отвязываем преподавателей штата
    db.query(User).filter(User.organizer_id == user_id).update({User.organizer_id: None})
    db.query(User).filter(User.id == user_id).delete(synchronize_session=False)


@router.get("/overview")
def overview(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    lessons_by_status = dict(
        db.query(Lesson.status, func.count(Lesson.id)).group_by(Lesson.status).all())
    return {
        "users_total": db.query(func.count(User.id)).scalar(),
        "users_blocked": db.query(func.count(User.id)).filter(User.is_blocked == True).scalar(),
        "organizers": db.query(func.count(User.id)).filter(User.is_organizer == True).scalar(),
        "telegram_connected": db.query(func.count(User.id)).filter(User.telegram_chat_id.isnot(None)).scalar(),
        "students_total": db.query(func.count(Student.id)).scalar(),
        "lessons_total": db.query(func.count(Lesson.id)).scalar(),
        "lessons_conducted": lessons_by_status.get(LessonStatus.conducted, 0),
        "lessons_scheduled": lessons_by_status.get(LessonStatus.scheduled, 0),
    }


@router.get("/users")
def users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    rows = db.query(User).order_by(User.created_at.desc()).all()
    org_names = {str(o.id): f"{o.first_name} {o.last_name}".strip()
                 for o in db.query(User).filter(User.is_organizer == True).all()}
    result = []
    for u in rows:
        result.append({
            "id": str(u.id),
            "email": u.email,
            "name": f"{u.first_name} {u.last_name}".strip(),
            "is_organizer": u.is_organizer,
            "is_admin": u.is_admin,
            "is_blocked": u.is_blocked,
            "organizer": org_names.get(str(u.organizer_id)) if u.organizer_id else None,
            "telegram_connected": bool(u.telegram_chat_id),
            "students": db.query(func.count(Student.id)).filter(Student.user_id == u.id).scalar(),
            "lessons": db.query(func.count(Lesson.id)).filter(Lesson.user_id == u.id).scalar(),
            "created_at": u.created_at.isoformat() if u.created_at else None,
        })
    return result


@router.patch("/users/{user_id}")
def update_user(user_id: str, is_blocked: bool = None, is_organizer: bool = None,
                db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, "Пользователь не найден")
    if u.id == admin.id and is_blocked:
        raise HTTPException(400, "Нельзя заблокировать самого себя")
    if is_blocked is not None:
        u.is_blocked = is_blocked
    if is_organizer is not None:
        u.is_organizer = is_organizer
        if not is_organizer:
            # сняли роль организатора — его штат отвязывается
            db.query(User).filter(User.organizer_id == u.id).update({User.organizer_id: None})
    db.commit()
    return {"status": "ok"}


@router.delete("/users/{user_id}")
def remove_user(user_id: str, db: Session = Depends(get_db),
                admin: User = Depends(require_admin)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, "Пользователь не найден")
    if u.id == admin.id:
        raise HTTPException(400, "Нельзя удалить самого себя")
    delete_user_data(db, u.id)
    db.commit()
    return {"status": "ok"}
