from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from .config import DATABASE_URL

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Мягкие миграции: добавляем колонки к уже существующим таблицам.
# CREATE IF NOT EXISTS для самих таблиц выполняет Base.metadata.create_all в main.py.
_COLUMN_MIGRATIONS = [
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS telegram_chat_id VARCHAR",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS telegram_link_code VARCHAR",
    "ALTER TABLE students ADD COLUMN IF NOT EXISTS reschedule_token VARCHAR",
    "ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_tg VARCHAR",
    "ALTER TABLE lessons ADD COLUMN IF NOT EXISTS notified BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE students ADD COLUMN IF NOT EXISTS grade INTEGER",
    "ALTER TABLE students ADD COLUMN IF NOT EXISTS price INTEGER",
    "ALTER TABLE lessons ADD COLUMN IF NOT EXISTS paid BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE lessons ADD COLUMN IF NOT EXISTS rescheduled_at TIMESTAMP",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS reschedule_min_notice_hours INTEGER NOT NULL DEFAULT 24",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS reschedule_max_per_month INTEGER NOT NULL DEFAULT 4",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS parent_notify_hours INTEGER NOT NULL DEFAULT 24",
    "ALTER TABLE lessons ADD COLUMN IF NOT EXISTS parent_notified BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS organizer_id UUID REFERENCES users(id)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS org_invite_code VARCHAR",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_admin BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_blocked BOOLEAN NOT NULL DEFAULT FALSE",
]

def ensure_schema():
    with engine.begin() as conn:
        # Переименование колонок (старое имя -> новое), если ещё не применено
        cols = {r[0] for r in conn.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'students'"))}
        if "subjects" in cols and "subject" not in cols:
            conn.execute(text("ALTER TABLE students RENAME COLUMN subjects TO subject"))
        for stmt in _COLUMN_MIGRATIONS:
            conn.execute(text(stmt))

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
