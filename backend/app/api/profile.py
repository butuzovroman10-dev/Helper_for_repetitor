# app/api/profile.py
import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserOut
from app.utils.security import get_current_user

router = APIRouter()

def _fresh_user(db: Session, user: User) -> User:
    """Перечитывает пользователя в сессии запроса: объект из get_current_user
    принадлежит уже закрытой сессии, изменения на нём терялись без commit."""
    u = db.query(User).filter(User.id == user.id).first()
    if not u:
        raise HTTPException(404, "User not found")
    return u

@router.get("/", response_model=UserOut)
def get_profile(user: User = Depends(get_current_user)):
    return user

@router.put("/sheet")
def bind_sheet(sheet_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _fresh_user(db, user).sheet_id = sheet_id
    db.commit()
    return {"status": "ok"}

@router.put("/notifications")
def update_notifications(enabled: bool = None, minutes: int = None,
                         db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    u = _fresh_user(db, user)
    if enabled is not None:
        u.notify_enabled = enabled
    if minutes is not None:
        u.notify_minutes = minutes
    db.commit()
    return {"status": "ok"}

@router.post("/telegram/code")
def telegram_code(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Выдаёт код, который преподаватель отправляет боту командой /link КОД."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # без похожих символов
    u = _fresh_user(db, user)
    u.telegram_link_code = "".join(secrets.choice(alphabet) for _ in range(8))
    db.commit()
    db.refresh(u)
    return {"code": u.telegram_link_code, "connected": bool(u.telegram_chat_id)}

@router.put("/reschedule-rules")
def reschedule_rules(min_notice_hours: int = None, max_per_month: int = None,
                     db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Правила самостоятельного переноса занятий учеником (0 = без ограничения)."""
    u = _fresh_user(db, user)
    if min_notice_hours is not None:
        if not (0 <= min_notice_hours <= 720):
            raise HTTPException(400, "min_notice_hours: 0–720")
        u.reschedule_min_notice_hours = min_notice_hours
    if max_per_month is not None:
        if not (0 <= max_per_month <= 31):
            raise HTTPException(400, "max_per_month: 0–31")
        u.reschedule_max_per_month = max_per_month
    db.commit()
    return {"min_notice_hours": u.reschedule_min_notice_hours,
            "max_per_month": u.reschedule_max_per_month}

@router.put("/parent-notify")
def parent_notify(hours: int = None, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    """Напоминание родителю о занятии за N часов (0 = выключено)."""
    u = _fresh_user(db, user)
    if hours is not None:
        if not (0 <= hours <= 168):
            raise HTTPException(400, "hours: 0–168")
        u.parent_notify_hours = hours
    db.commit()
    return {"parent_notify_hours": u.parent_notify_hours}

@router.delete("/")
def delete_account(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Удаление аккаунта и всех персональных данных (152-ФЗ: право на удаление)."""
    from app.api.admin import delete_user_data
    delete_user_data(db, user.id)
    db.commit()
    return {"status": "deleted"}


@router.post("/digest")
def digest_now(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Отправить недельную сводку (преподавателю и родителям) прямо сейчас."""
    from app.tasks.weekly_digest import send_user_digests
    result = send_user_digests(str(user.id))
    return {"status": "ok", **result}
