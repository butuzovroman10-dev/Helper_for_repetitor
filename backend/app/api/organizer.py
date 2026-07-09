from fastapi import APIRouter, Depends
from app.database import get_db
from app.models.user import User
from app.models.student import Student
from app.utils.security import require_organizer

router = APIRouter()

@router.get("/users")
def list_teachers(db = Depends(get_db), user = Depends(require_organizer)):
    return db.query(User).filter(User.is_organizer == False).all()

@router.get("/users/{user_id}/students")
def teacher_students(user_id: str, db = Depends(get_db), user = Depends(require_organizer)):
    return db.query(Student).filter(Student.user_id == user_id).all()