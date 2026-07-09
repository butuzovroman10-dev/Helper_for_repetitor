# app/api/profile.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserOut
from app.utils.security import get_current_user

router = APIRouter()

@router.get("/", response_model=UserOut)
def get_profile(user: User = Depends(get_current_user)):
    return user

@router.put("/sheet")
def bind_sheet(sheet_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    user.sheet_id = sheet_id
    db.commit()
    return {"status": "ok"}

@router.put("/notifications")
def update_notifications(enabled: bool = None, minutes: int = None,
                         db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    if enabled is not None:
        user.notify_enabled = enabled
    if minutes is not None:
        user.notify_minutes = minutes
    db.commit()
    return {"status": "ok"}