import uuid
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base

class Student(Base):
    __tablename__ = "students"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String)
    subjects = Column(Text)          # через запятую
    parent_name = Column(String)
    phone = Column(String)
    tg_account = Column(String)
    notes = Column(Text)
    created_at = Column(DateTime, server_default="now()")