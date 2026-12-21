import uuid
from sqlalchemy import Column, Integer, Time, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base

class AvailabilityWindow(Base):
    """
    Окно доступности по дням недели.
    Привязывается либо к преподавателю (user_id), либо к ученику (student_id).
    day_of_week: 0 = понедельник ... 6 = воскресенье.
    """
    __tablename__ = "availability_windows"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=True)
    day_of_week = Column(Integer, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
