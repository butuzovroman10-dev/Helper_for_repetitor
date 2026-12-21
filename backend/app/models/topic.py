import uuid
from sqlalchemy import Column, String, Boolean, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base

class StudentTopic(Base):
    __tablename__ = "student_topics"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False)
    source = Column(String, default="ege")   # ege | oge | custom
    done = Column(Boolean, default=False)
    sort = Column(Integer, default=0)

    student = relationship("Student", back_populates="topics")
