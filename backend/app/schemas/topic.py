# app/schemas/topic.py
from pydantic import BaseModel, ConfigDict
from typing import Optional
import uuid

class TopicOut(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    name: str
    source: str
    done: bool
    sort: int

    model_config = ConfigDict(from_attributes=True)

class TopicCreate(BaseModel):
    name: str
    source: Optional[str] = "custom"

class TopicPatch(BaseModel):
    done: Optional[bool] = None
    name: Optional[str] = None
