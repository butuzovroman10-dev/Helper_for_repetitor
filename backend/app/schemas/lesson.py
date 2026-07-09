from pydantic import BaseModel, validator
from typing import Optional, List
from datetime import datetime
from app.models.lesson import LessonStatus, HomeworkStatus

class LessonCreate(BaseModel):
    student_id: str
    scheduled_time: datetime
    duration_minutes: int = 60
    # Если задан recurrence_rule (RFC 5545), создаётся серия
    recurrence_rule: Optional[str] = None
    recurrence_count: Optional[int] = 10   # количество повторений

class LessonOut(BaseModel):
    id: str
    student_id: str
    user_id: str
    scheduled_time: str
    duration_minutes: int
    status: str
    homework_status: str
    recurrence_index: Optional[int]
    recurrence_total: Optional[int]

    class Config:
        orm_mode = True

class LessonStatusUpdate(BaseModel):
    action: str  # "conducted", "homework", "completed", "miss_teacher", "cancel_student", "cancel_teacher"

class BulkLessonUpdate(BaseModel):
    lesson_ids: List[str]
    action: str  # "conducted", "homework", "completed"