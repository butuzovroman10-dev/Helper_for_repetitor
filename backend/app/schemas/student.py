from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional
from datetime import datetime
import uuid

class StudentBase(BaseModel):
    first_name: str
    last_name: Optional[str] = ""
    subject: str = ""
    grade: Optional[int] = None
    price: Optional[int] = None
    parent_name: Optional[str] = ""
    parent_tg: Optional[str] = ""
    phone: Optional[str] = ""
    tg_account: Optional[str] = ""
    notes: Optional[str] = ""

class StudentCreate(StudentBase):
    @field_validator("subject")
    @classmethod
    def single_subject(cls, v: str) -> str:
        v = (v or "").strip()
        if not v:
            raise ValueError("Укажите предмет")
        if any(sep in v for sep in (",", ";")):
            raise ValueError("Один предмет на карточку. Для другого предмета создайте отдельную карточку ученика")
        return v

class StudentOut(StudentBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
