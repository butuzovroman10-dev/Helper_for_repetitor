# app/api/students.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.student import Student
from app.schemas.student import StudentCreate, StudentOut
from app.utils.security import get_current_user
from app.models.user import User

router = APIRouter()

@router.get("/", response_model=list[StudentOut])
def list_students(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Student).filter(Student.user_id == user.id).all()

@router.post("/", response_model=StudentOut)
def create_student(data: StudentCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    student = Student(**data.dict(), user_id=user.id)
    db.add(student)
    db.commit()
    db.refresh(student)
    return student

@router.get("/{student_id}", response_model=StudentOut)
def get_student(student_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    student = db.query(Student).filter(Student.id == student_id, Student.user_id == user.id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    return student

@router.put("/{student_id}", response_model=StudentOut)
def update_student(student_id: str, data: StudentCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    student = db.query(Student).filter(Student.id == student_id, Student.user_id == user.id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    for key, value in data.dict().items():
        setattr(student, key, value)
    db.commit()
    db.refresh(student)
    return student

@router.delete("/{student_id}")
def delete_student(student_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    student = db.query(Student).filter(Student.id == student_id, Student.user_id == user.id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    db.delete(student)
    db.commit()
    return {"status": "deleted"}