# app/api/organizer.py
# Мультипреподаватель: организатор (руководитель) и его штат преподавателей.
# Привязка — по коду-приглашению; статистика по каждому преподавателю штата.
import secrets
from collections import defaultdict
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.student import Student
from app.api.stats import _student_stats
from app.utils.security import get_current_user, require_organizer

router = APIRouter()


def _fresh(db: Session, user_id) -> User:
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, "Пользователь не найден")
    return u


def _my_teacher(db: Session, organizer: User, teacher_id: str) -> User:
    """Преподаватель должен входить в штат именно этого организатора."""
    t = db.query(User).filter(User.id == teacher_id,
                              User.organizer_id == organizer.id).first()
    if not t:
        raise HTTPException(404, "Преподаватель не найден в вашем штате")
    return t


def _teacher_stats(db: Session, teacher: User) -> dict:
    students = db.query(Student).filter(Student.user_id == teacher.id).all()
    per_student = [_student_stats(db, s) for s in students]
    agg = {
        "students": len(students),
        "lessons_total": 0, "lessons_conducted": 0, "lessons_upcoming": 0,
        "lessons_cancelled": 0, "minutes_conducted": 0,
        "topics_total": 0, "topics_done": 0, "earned": 0, "debt": 0,
    }
    by_subject = defaultdict(lambda: {
        "subject": "", "students": 0, "lessons_conducted": 0,
        "minutes_conducted": 0, "earned": 0, "debt": 0,
    })
    for row in per_student:
        for k in ("lessons_total", "lessons_conducted", "lessons_upcoming",
                  "lessons_cancelled", "minutes_conducted",
                  "topics_total", "topics_done", "earned", "debt"):
            agg[k] += row[k]
        subj = by_subject[row["subject"]]
        subj["subject"] = row["subject"]
        subj["students"] += 1
        for k in ("lessons_conducted", "minutes_conducted", "earned", "debt"):
            subj[k] += row[k]
    return {
        "teacher_id": str(teacher.id),
        "name": f"{teacher.first_name} {teacher.last_name}".strip(),
        "email": teacher.email,
        "telegram_connected": bool(teacher.telegram_chat_id),
        **agg,
        "per_subject": sorted(by_subject.values(), key=lambda x: x["subject"]),
    }


@router.get("/teachers")
def my_staff(db: Session = Depends(get_db), org: User = Depends(require_organizer)):
    """Штат организатора со статистикой по каждому преподавателю."""
    teachers = (db.query(User)
                .filter(User.organizer_id == org.id, User.is_blocked == False)
                .order_by(User.created_at).all())
    per_teacher = [_teacher_stats(db, t) for t in teachers]
    totals = {k: sum(t[k] for t in per_teacher) for k in (
        "students", "lessons_total", "lessons_conducted", "lessons_upcoming",
        "lessons_cancelled", "minutes_conducted", "topics_total", "topics_done",
        "earned", "debt")}
    return {"teachers": per_teacher, "totals": totals,
            "invite_code": org.org_invite_code}


@router.get("/teachers/{teacher_id}")
def teacher_detail(teacher_id: str, db: Session = Depends(get_db),
                   org: User = Depends(require_organizer)):
    """Детальная статистика одного преподавателя штата: по ученикам и предметам."""
    teacher = _my_teacher(db, org, teacher_id)
    students = db.query(Student).filter(Student.user_id == teacher.id).all()
    return {**_teacher_stats(db, teacher),
            "per_student": [_student_stats(db, s) for s in students]}


@router.post("/invite-code")
def invite_code(regenerate: bool = False, db: Session = Depends(get_db),
                org: User = Depends(require_organizer)):
    """Код-приглашение организатора. Преподаватель вводит его у себя в «Команде»."""
    u = _fresh(db, org.id)
    if regenerate or not u.org_invite_code:
        u.org_invite_code = "ORG-" + secrets.token_hex(4).upper()
        db.commit()
    return {"invite_code": u.org_invite_code}


@router.post("/join")
def join_org(code: str, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    """Присоединиться к организатору по коду-приглашению."""
    org = db.query(User).filter(User.org_invite_code == code.strip().upper(),
                                User.is_organizer == True).first()
    if not org:
        raise HTTPException(404, "Код не найден. Уточните код у руководителя.")
    if org.id == user.id:
        raise HTTPException(400, "Нельзя присоединиться к самому себе")
    u = _fresh(db, user.id)
    u.organizer_id = org.id
    db.commit()
    return {"status": "ok",
            "organizer": f"{org.first_name} {org.last_name}".strip()}


@router.post("/leave")
def leave_org(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    u = _fresh(db, user.id)
    u.organizer_id = None
    db.commit()
    return {"status": "ok"}


@router.delete("/teachers/{teacher_id}")
def detach_teacher(teacher_id: str, db: Session = Depends(get_db),
                   org: User = Depends(require_organizer)):
    """Отвязать преподавателя от штата (его ученики и занятия сохраняются)."""
    teacher = _my_teacher(db, org, teacher_id)
    teacher.organizer_id = None
    db.commit()
    return {"status": "ok"}


# --- Совместимость со старым API (теперь строго в пределах своего штата) ---

@router.get("/users")
def list_teachers(db: Session = Depends(get_db), org: User = Depends(require_organizer)):
    return db.query(User).filter(User.organizer_id == org.id).all()


@router.get("/users/{user_id}/students")
def teacher_students(user_id: str, db: Session = Depends(get_db),
                     org: User = Depends(require_organizer)):
    _my_teacher(db, org, user_id)
    return db.query(Student).filter(Student.user_id == user_id).all()
