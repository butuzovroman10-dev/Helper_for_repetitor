import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=True)
    google_id = Column(String, unique=True, nullable=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    is_organizer = Column(Boolean, default=False)
    access_token = Column(Text, nullable=True)      # encrypted
    refresh_token = Column(Text, nullable=True)     # encrypted
    token_expiry = Column(DateTime, nullable=True)
    sheet_id = Column(String, nullable=True)
    notify_enabled = Column(Boolean, default=False)
    notify_minutes = Column(Integer, default=30)
    created_at = Column(DateTime, server_default="now()")