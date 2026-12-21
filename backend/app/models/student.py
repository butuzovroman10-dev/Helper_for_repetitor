import uuid
from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base

class Student(Base):
    __tablename__ = "students"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String)
    subject = Column(Text)           # ровно один предмет; для другого предмета — отдельная карточка
    grade = Column(Integer)          # класс (1–11); 9 → ОГЭ, 10–11 → ЕГЭ
    price = Column(Integer)          # стоимость одного занятия, руб.
    parent_name = Column(String)
    parent_tg = Column(String)       # Telegram родителя (username)
    phone = Column(String)
    tg_account = Column(String)
    notes = Column(Text)
    reschedule_token = Column(String, unique=True, nullable=True)  # токен публичной ссылки для переноса
    created_at = Column(DateTime, server_default="now()")

    topics = relationship("StudentTopic", cascade="all, delete-orphan",
                          order_by="StudentTopic.sort", back_populates="student")
