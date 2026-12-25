import uuid
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class Payment(Base):
    """Платёж ЮKassa за занятие/ученика."""
    __tablename__ = "payments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    lesson_id = Column(UUID(as_uuid=True), ForeignKey("lessons.id"), nullable=True)
    yookassa_id = Column(String, unique=True, nullable=True)   # id платежа в ЮKassa
    amount = Column(Integer, nullable=False)                   # рубли
    description = Column(String)
    status = Column(String, default="pending")                 # pending/succeeded/canceled
    payment_url = Column(String)                               # ссылка для плательщика
    created_at = Column(DateTime, server_default="now()")
    paid_at = Column(DateTime, nullable=True)
