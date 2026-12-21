# app/tasks/telegram_tasks.py
# Приём сообщений бота (long polling через Celery beat) и привязка чатов к пользователям.
import redis
from app.tasks.celery_app import celery_app
from app.config import REDIS_URL, TELEGRAM_BOT_TOKEN
from app.database import SessionLocal
from app.models.user import User
from app.services.telegram import send_message, get_updates

_redis = redis.Redis.from_url(REDIS_URL)
_OFFSET_KEY = "tg:offset"
_CHAT_MAP_KEY = "tg:chats"  # username -> chat_id (для уведомлений родителей)


def _handle_message(db, text: str, chat_id: str, username: str = None):
    # Запоминаем chat_id по username — по нему находим родителей для уведомлений
    if username:
        _redis.hset(_CHAT_MAP_KEY, username.lower(), str(chat_id))

    if text.startswith("/start"):
        send_message(chat_id,
            "Привет! Я бот TutorCRM.\n"
            "Чтобы получать уведомления о переносах и напоминания, "
            "откройте «Настройки» на сайте, нажмите «Сгенерировать код» и отправьте мне:\n"
            "/link ВАШ_КОД")
        return

    if text.startswith("/link"):
        parts = text.split(maxsplit=1)
        code = parts[1].strip() if len(parts) > 1 else ""
        user = None
        if code:
            user = db.query(User).filter(User.telegram_link_code == code).first()
        if user:
            user.telegram_chat_id = str(chat_id)
            db.commit()
            send_message(chat_id, f"Готово, {user.first_name}! Уведомления приходить сюда.")
        else:
            send_message(chat_id, "Код не найден. Получите новый код в настройках сайта.")
        return

    send_message(chat_id, "Команды: /start — справка, /link КОД — привязка аккаунта.")


@celery_app.task
def poll_telegram_updates():
    if not TELEGRAM_BOT_TOKEN:
        return
    raw = _redis.get(_OFFSET_KEY)
    offset = int(raw) if raw else None
    updates = get_updates(offset)
    if not updates:
        return
    db = SessionLocal()
    try:
        for upd in updates:
            _redis.set(_OFFSET_KEY, upd["update_id"] + 1)
            msg = upd.get("message") or {}
            text = (msg.get("text") or "").strip()
            chat_id = msg.get("chat", {}).get("id")
            username = (msg.get("from") or {}).get("username")
            if text and chat_id:
                _handle_message(db, text, str(chat_id), username)
    finally:
        db.close()
