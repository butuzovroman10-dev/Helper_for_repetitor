from pydantic import BaseModel
from uuid import UUID
from datetime import datetime

class ScheduleGenerate(BaseModel):
    student_id: UUID
    weeks: int = 4                 # на сколько недель вперёд составить расписание
    lessons_per_week: int = 1      # сколько занятий в неделю
    duration_minutes: int = 60

class PublicReschedule(BaseModel):
    token: str
    lesson_id: UUID
    new_time: datetime
