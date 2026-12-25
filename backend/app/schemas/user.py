from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional
from uuid import UUID

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    is_organizer: bool = False
    consent: bool = False  # согласие на обработку ПДн (152-ФЗ, ст. 9)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: UUID
    email: str
    first_name: str
    last_name: str
    is_organizer: bool
    organizer_id: Optional[UUID] = None
    is_admin: bool = False
    notify_enabled: bool
    notify_minutes: int
    sheet_id: Optional[str] = None
    telegram_connected: bool = False
    reschedule_min_notice_hours: int = 24
    reschedule_max_per_month: int = 4
    parent_notify_hours: int = 24

    model_config = ConfigDict(from_attributes=True)
