from celery import Celery
from celery.schedules import crontab
import os
from app.config import REDIS_URL

celery_app = Celery("tutor", broker=REDIS_URL, backend=REDIS_URL)

# Локальный режим без брокера: задачи выполняются синхронно (CELERY_EAGER=1)
celery_app.conf.task_always_eager = os.getenv("CELERY_EAGER", "0") == "1"
celery_app.conf.task_eager_propagates = True

celery_app.conf.beat_schedule = {
    "poll-telegram-updates": {
        "task": "app.tasks.telegram_tasks.poll_telegram_updates",
        "schedule": 30.0,
    },
    "send-lesson-reminders": {
        "task": "app.tasks.reminders.send_lesson_reminders",
        "schedule": 60.0,
    },
    # Еженедельная сводка: понедельник 18:00
    "weekly-digest": {
        "task": "app.tasks.weekly_digest.send_all_weekly_digests",
        "schedule": crontab(minute=0, hour=18, day_of_week=1),
    },
}

celery_app.conf.timezone = "Europe/Moscow"
