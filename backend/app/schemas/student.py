from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime
import uuid

class StudentCreate(BaseModel):
    first_name: str
    last_name: Optional[str] = ""
    subjects: Optional[str] = ""
    parent_name: Optional[str] = ""
    phone: Optional[str] = ""
    tg_account: Optional[str] = ""
    notes: Optional[str] = ""

class StudentOut(StudentCreate):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)