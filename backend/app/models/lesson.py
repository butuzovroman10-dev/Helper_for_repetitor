import uuid, enum
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Enum as SqlEnum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base

class LessonStatus(str, enum.Enum):
    scheduled = "scheduled"
    conducted = "conducted"
    cancelled_teacher = "cancelled_teacher"
    cancelled_student = "cancelled_student"
    missed_teacher = "missed_teacher"

class HomeworkStatus(str, enum.Enum):
    none = "none"
    assigned = "assigned"
    done = "done"

class Lesson(Base):
    __tablename__ = "lessons"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    scheduled_time = Column(DateTime, nullable=False)
    duration_minutes = Column(Integer, default=60)
    status = Column(SqlEnum(LessonStatus), default=LessonStatus.scheduled)
    homework_status = Column(SqlEnum(HomeworkStatus), default=HomeworkStatus.none)
    google_event_id = Column(String, nullable=True)
    notified = Column(Boolean, default=False)  # напоминание преподавателю уже отправлено
    parent_notified = Column(Boolean, default=False)  # напоминание родителю уже отправлено
    paid = Column(Boolean, default=False)      # занятие оплачено
    rescheduled_at = Column(DateTime, nullable=True)  # последний перенос (для лимита в месяц)
    # номер занятия в серии (для отображения "Повторение 2 из 10")
    recurrence_index = Column(Integer, nullable=True)
    recurrence_total = Column(Integer, nullable=True)
    created_at = Column(DateTime, server_default="now()")

    student = relationship("Student")
    user = relationship("User")
