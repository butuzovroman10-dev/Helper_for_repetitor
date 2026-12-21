from pydantic import BaseModel, ConfigDict
from typing import Optional
from uuid import UUID
from datetime import time

class AvailabilityWindowIn(BaseModel):
    day_of_week: int          # 0 = Пн ... 6 = Вс
    start_time: time
    end_time: time

class AvailabilityWindowPatch(BaseModel):
    day_of_week: Optional[int] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None

class AvailabilityWindowOut(AvailabilityWindowIn):
    id: UUID
    user_id: Optional[UUID] = None
    student_id: Optional[UUID] = None

    model_config = ConfigDict(from_attributes=True)
