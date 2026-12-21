# app/tasks/reminders.py
# Напоминания о занятиях в Telegram + уведомления о переносах и новых расписаниях.
from datetime import datetime, timedelta
import redis
from app.tasks.celery_app import celery_app
from app.config import REDIS_URL
from app.database import SessionLocal
from app.models.lesson import Lesson, LessonStatus
from app.models.user import User
from app.services.telegram import send_message

_redis = redis.Redis.from_url(REDIS_URL)
_CHAT_MAP_KEY = "tg:chats"


def _lesson_label(lesson) -> str:
    name = f"{lesson.student.first_name} {lesson.student.last_name or ''}".strip()
    when = lesson.scheduled_time.strftime("%d.%m.%Y %H:%M")
    return f"{name} — {when}"


@celery_app.task
def send_lesson_reminders():
    db = SessionLocal()
    try:
        now = datetime.now()
        users = db.query(User).filter(
            User.notify_enabled == True,
            User.telegram_chat_id.isnot(None),
        ).all()
        for user in users:
            horizon = now + timedelta(minutes=user.notify_minutes or 30)
            lessons = db.query(Lesson).filter(
                Lesson.user_id == user.id,
                Lesson.status == LessonStatus.scheduled,
                Lesson.notified == False,
                Lesson.scheduled_time > now,
                Lesson.scheduled_time <= horizon,
            ).all()
            for lesson in lessons:
                s = lesson.student
                send_message(user.telegram_chat_id,
                    f"⏰ <b>Через {user.notify_minutes} мин занятие</b>\n"
                    f"🕐 {lesson.scheduled_time.strftime('%H:%M')} · "
                    f"{s.first_name} {s.last_name or ''} · {s.subject or ''}",
                    parse_mode="HTML")
                lesson.notified = True

        # Напоминания родителям: за parent_notify_hours до занятия,
        # если username родителя известен боту (есть его chat_id).
        users = db.query(User).filter(User.parent_notify_hours > 0).all()
        for user in users:
            horizon = now + timedelta(hours=user.parent_notify_hours or 24)
            lessons = db.query(Lesson).filter(
                Lesson.user_id == user.id,
                Lesson.status == LessonStatus.scheduled,
                Lesson.parent_notified == False,
                Lesson.scheduled_time > now,
                Lesson.scheduled_time <= horizon,
            ).all()
            for lesson in lessons:
                s = lesson.student
                parent_tg = (s.parent_tg or "").strip().lstrip("@").lower()
                if not parent_tg:
                    lesson.parent_notified = True  # некуда слать — больше не пытаемся
                    continue
                parent_chat = _redis.hget(_CHAT_MAP_KEY, parent_tg)
                if parent_chat:
                    hours = user.parent_notify_hours
                    send_message(parent_chat.decode(),
                        f"⏰ <b>Напоминание о занятии</b>\n"
                        f"{s.first_name} {s.last_name or ''} · {s.subject or ''}\n"
                        f"🕐 {lesson.scheduled_time.strftime('%d.%m %H:%M')}"
                        f"{f' · через {hours} ч' if hours >= 1 else ''}",
                        parse_mode="HTML")
                    lesson.parent_notified = True
        db.commit()
    finally:
        db.close()


@celery_app.task
def notify_lesson_rescheduled(user_id: str, lesson_id: str, old_time: str):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
        if not user or not lesson:
            return
        s = lesson.student
        name = f"{s.first_name} {s.last_name or ''}".strip()
        text = (f"📅 <b>Перенос занятия</b>\n"
                f"{name} · {s.subject or ''}\n"
                f"❌ Было: {old_time}\n"
                f"✅ Стало: {lesson.scheduled_time.strftime('%d.%m.%Y %H:%M')}")
        if user.telegram_chat_id:
            send_message(user.telegram_chat_id, text, parse_mode="HTML")
        # Уведомляем родителя, если его username известен боту
        parent_tg = (s.parent_tg or "").strip().lstrip("@").lower()
        if parent_tg:
            parent_chat = _redis.hget(_CHAT_MAP_KEY, parent_tg)
            if parent_chat:
                send_message(parent_chat.decode(), text, parse_mode="HTML")
    finally:
        db.close()


@celery_app.task
def notify_schedule_generated(user_id: str, student_name: str, count: int, first_time: str):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.telegram_chat_id:
            return
        send_message(user.telegram_chat_id,
            f"✅ <b>Составлено расписание</b>\n"
            f"{student_name} — {count} занятий.\n"
            f"Первое: {first_time}", parse_mode="HTML")
    finally:
        db.close()
