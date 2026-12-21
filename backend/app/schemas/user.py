from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional
from uuid import UUID

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    is_organizer: bool = False

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: UUID
    email: str
    first_name: str
    last_name: str
    is_organizer: bool
    notify_enabled: bool
    notify_minutes: int
    sheet_id: Optional[str] = None
    telegram_connected: bool = False
    reschedule_min_notice_hours: int = 24
    reschedule_max_per_month: int = 4
    parent_notify_hours: int = 24

    model_config = ConfigDict(from_attributes=True)
