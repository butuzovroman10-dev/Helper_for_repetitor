import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, ForeignKey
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
    # Мультипреподаватель: преподаватель привязан к организатору (руководителю)
    organizer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    org_invite_code = Column(String, nullable=True)  # код-приглашение организатора
    # Админ-панель и модерация
    is_admin = Column(Boolean, default=False)
    is_blocked = Column(Boolean, default=False)
    access_token = Column(Text, nullable=True)      # encrypted
    refresh_token = Column(Text, nullable=True)     # encrypted
    token_expiry = Column(DateTime, nullable=True)
    sheet_id = Column(String, nullable=True)
    notify_enabled = Column(Boolean, default=False)
    notify_minutes = Column(Integer, default=30)
    telegram_chat_id = Column(String, nullable=True)    # чат преподавателя для уведомлений
    telegram_link_code = Column(String, nullable=True)  # разовый код привязки Telegram
    # Правила переноса занятий учеником (критика: защита от хаоса)
    reschedule_min_notice_hours = Column(Integer, default=24)   # не позднее чем за N часов до урока
    reschedule_max_per_month = Column(Integer, default=4)       # лимит бесплатных переносов в месяц
    # Напоминание родителю о занятии за N часов (0 = выключено)
    parent_notify_hours = Column(Integer, default=24)
    created_at = Column(DateTime, server_default="now()")

    @property
    def telegram_connected(self) -> bool:
        return bool(self.telegram_chat_id)
