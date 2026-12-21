# app/api/availability.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.availability import AvailabilityWindow
from app.models.student import Student
from app.schemas.availability import AvailabilityWindowIn, AvailabilityWindowPatch, AvailabilityWindowOut
from app.utils.security import get_current_user
from app.models.user import User

router = APIRouter()


def _validate(data: AvailabilityWindowIn):
    if not (0 <= data.day_of_week <= 6):
        raise HTTPException(400, "day_of_week должен быть от 0 (Пн) до 6 (Вс)")
    if data.start_time >= data.end_time:
        raise HTTPException(400, "start_time должен быть раньше end_time")


def _apply_patch(w: AvailabilityWindow, data: AvailabilityWindowPatch):
    day = data.day_of_week if data.day_of_week is not None else w.day_of_week
    start = data.start_time if data.start_time is not None else w.start_time
    end = data.end_time if data.end_time is not None else w.end_time
    if not (0 <= day <= 6):
        raise HTTPException(400, "day_of_week должен быть от 0 (Пн) до 6 (Вс)")
    if start >= end:
        raise HTTPException(400, "start_time должен быть раньше end_time")
    w.day_of_week, w.start_time, w.end_time = day, start, end


# --- Окна преподавателя ---

@router.get("/", response_model=list[AvailabilityWindowOut])
def my_windows(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(AvailabilityWindow).filter(AvailabilityWindow.user_id == user.id).all()


@router.post("/", response_model=AvailabilityWindowOut)
def add_window(data: AvailabilityWindowIn, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    _validate(data)
    w = AvailabilityWindow(user_id=user.id, **data.dict())
    db.add(w)
    db.commit()
    db.refresh(w)
    return w


@router.delete("/{window_id}")
def delete_window(window_id: str, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    w = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.id == window_id, AvailabilityWindow.user_id == user.id).first()
    if not w:
        raise HTTPException(404, "Window not found")
    db.delete(w)
    db.commit()
    return {"status": "deleted"}


@router.patch("/{window_id}", response_model=AvailabilityWindowOut)
def update_window(window_id: str, data: AvailabilityWindowPatch, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    w = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.id == window_id, AvailabilityWindow.user_id == user.id).first()
    if not w:
        raise HTTPException(404, "Window not found")
    _apply_patch(w, data)
    db.commit()
    db.refresh(w)
    return w


# --- Окна ученика ---

def _owned_student(student_id: str, user: User, db: Session) -> Student:
    student = db.query(Student).filter(Student.id == student_id, Student.user_id == user.id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    return student


@router.get("/students/{student_id}", response_model=list[AvailabilityWindowOut])
def student_windows(student_id: str, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    _owned_student(student_id, user, db)
    return db.query(AvailabilityWindow).filter(AvailabilityWindow.student_id == student_id).all()


@router.post("/students/{student_id}", response_model=AvailabilityWindowOut)
def add_student_window(student_id: str, data: AvailabilityWindowIn,
                       db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _validate(data)
    _owned_student(student_id, user, db)
    w = AvailabilityWindow(student_id=student_id, **data.dict())
    db.add(w)
    db.commit()
    db.refresh(w)
    return w


@router.delete("/students/{student_id}/{window_id}")
def delete_student_window(student_id: str, window_id: str, db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    _owned_student(student_id, user, db)
    w = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.id == window_id, AvailabilityWindow.student_id == student_id).first()
    if not w:
        raise HTTPException(404, "Window not found")
    db.delete(w)
    db.commit()
    return {"status": "deleted"}


@router.patch("/students/{student_id}/{window_id}", response_model=AvailabilityWindowOut)
def update_student_window(student_id: str, window_id: str, data: AvailabilityWindowPatch,
                          db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _owned_student(student_id, user, db)
    w = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.id == window_id, AvailabilityWindow.student_id == student_id).first()
    if not w:
        raise HTTPException(404, "Window not found")
    _apply_patch(w, data)
    db.commit()
    db.refresh(w)
    return w
