from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from uuid import UUID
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
    id: UUID
    student_id: UUID
    user_id: UUID
    scheduled_time: datetime
    duration_minutes: int
    status: str
    homework_status: str
    paid: bool = False
    recurrence_index: Optional[int]
    recurrence_total: Optional[int]

    model_config = ConfigDict(from_attributes=True)

class LessonStatusUpdate(BaseModel):
    action: str  # "conducted", "homework", "completed", "miss_teacher", "cancel_student", "cancel_teacher"

class LessonUpdate(BaseModel):
    """Перенос/изменение блока (из календаря)."""
    scheduled_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    paid: Optional[bool] = None

class BulkLessonUpdate(BaseModel):
    lesson_ids: List[UUID]
    action: str  # "conducted", "homework", "completed"
