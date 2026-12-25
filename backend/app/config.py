import os
import secrets
from dotenv import load_dotenv

load_dotenv()

_raw_db_url = os.getenv("DATABASE_URL", "postgresql://tutor:tutor@localhost:5432/tutor_db")
# SQLAlchemy 2.x по схеме postgresql:// по умолчанию тянет psycopg v3,
# а в проекте используется psycopg2-binary — явно указываем драйвер.
if _raw_db_url.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg2://" + _raw_db_url[len("postgresql://"):]
else:
    DATABASE_URL = _raw_db_url
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
# JWT_SECRET обязателен в проде. Если не задан — генерируется случайный при старте
# (сессии тогда сбрасываются при перезапуске, но в коде нет статического секрета).
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
JWT_ALGORITHM = "HS256"
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")  # Fernet key
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
# Long polling бота в процессе backend: удобно локально, в продакшене —
# выключить (0) и оставить Celery-воркеру, иначе 409 Conflict между воркерами
TELEGRAM_POLLER = os.getenv("TELEGRAM_POLLER", "1") == "1"
# Публичный URL фронтенда — куда бэкенд редиректит после Google OAuth
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:5173")
# Публичный URL самого backend (для Telegram Mini App: /miniapp).
# В проде — HTTPS-домен backend, иначе Telegram не откроет web_app.
BACKEND_PUBLIC_URL = os.getenv("BACKEND_PUBLIC_URL", "http://localhost:8000")
# Разрешённые origins для CORS (через запятую)
ALLOWED_ORIGINS = [o.strip() for o in os.getenv(
    "ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000"
).split(",") if o.strip()]
# Часовой пояс для событий Google Calendar
TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow")
# Администраторы платформы (email через запятую) — получают is_admin при старте
ADMIN_EMAILS = [e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()]
# ЮKassa (приём оплаты): shopId и секретный ключ из личного кабинета
YOOKASSA_SHOP_ID = os.getenv("YOOKASSA_SHOP_ID", "")
YOOKASSA_SECRET_KEY = os.getenv("YOOKASSA_SECRET_KEY", "")
