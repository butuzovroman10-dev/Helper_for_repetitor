# app/tasks/weekly_digest.py
# Еженедельная сводка в Telegram: преподавателю (по всем ученикам) и родителям (по своим детям).
from datetime import datetime, timedelta

import redis

from app.tasks.celery_app import celery_app
from app.config import REDIS_URL
from app.database import SessionLocal
from app.models.lesson import Lesson, LessonStatus, HomeworkStatus
from app.models.student import Student
from app.models.topic import StudentTopic
from app.models.user import User
from app.services.telegram import send_message

_CHAT_MAP_KEY = "tg:chats"

try:
    _redis = redis.Redis.from_url(REDIS_URL, socket_connect_timeout=1, socket_timeout=1)
    _redis.ping()
except Exception:
    _redis = None


def _parent_chat(parent_tg: str):
    """chat_id родителя по его username (если родитель хоть раз писал боту)."""
    if not parent_tg or _redis is None:
        return None
    try:
        raw = _redis.hget(_CHAT_MAP_KEY, parent_tg.strip().lstrip("@").lower())
        return raw.decode() if raw else None
    except Exception:
        return None


def _student_block(db, student: Student, start: datetime, end: datetime) -> dict:
    lessons = db.query(Lesson).filter(
        Lesson.student_id == student.id,
        Lesson.scheduled_time >= start,
        Lesson.scheduled_time <= end,
        Lesson.status == LessonStatus.conducted,
    ).all()
    conducted = len(lessons)
    hw_done = sum(1 for l in lessons if l.homework_status == HomeworkStatus.done)
    hw_total = sum(1 for l in lessons if l.homework_status != HomeworkStatus.none)
    unpaid = sum(1 for l in lessons if not l.paid)
    minutes = sum(l.duration_minutes or 0 for l in lessons)
    topics = db.query(StudentTopic).filter(StudentTopic.student_id == student.id).all()
    t_done = sum(1 for t in topics if t.done)
    pct = round(100 * t_done / len(topics)) if topics else None
    price = student.price or 0
    return {
        "name": f"{student.first_name} {student.last_name or ''}".strip(),
        "conducted": conducted,
        "minutes": minutes,
        "hw_done": hw_done,
        "hw_total": hw_total,
        "topics_pct": pct,
        "price": price,
        "debt": price * unpaid,
    }


def _fmt_block(b: dict, with_money: bool) -> str:
    hw = f" · ДЗ {b['hw_done']}/{b['hw_total']}" if b["hw_total"] else ""
    topics = f" · темы {b['topics_pct']}%" if b["topics_pct"] is not None else ""
    money = f" · к оплате {b['debt']} ₽" if with_money and b["debt"] else ""
    if b["conducted"] == 0:
        return f"· {b['name']}: занятий не было"
    return (f"· {b['name']}: {b['conducted']} зан. "
            f"({b['minutes'] // 60} ч {b['minutes'] % 60:02d} мин){hw}{topics}{money}")


def send_user_digests(user_id: str) -> dict:
    """Отправляет сводку преподавателю и сводки родителям его учеников."""
    db = SessionLocal()
    sent = {"teacher": False, "parents": 0, "students": 0}
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return sent
        end = datetime.now()
        start = (end - timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)
        period = f"{start.strftime('%d.%m')} — {(end - timedelta(days=1)).strftime('%d.%m')}"
        students = db.query(Student).filter(Student.user_id == user.id).all()
        blocks = [_student_block(db, s, start, end) for s in students]
        sent["students"] = len(students)

        if user.telegram_chat_id and any(b["conducted"] for b in blocks):
            total_debt = sum(b["debt"] for b in blocks)
            lines = [f"📈 <b>Недельная сводка</b> ({period})\n"]
            lines += [_fmt_block(b, with_money=True) for b in blocks]
            if total_debt:
                lines.append(f"\n💰 Итого к оплате: {total_debt} ₽")
            send_message(user.telegram_chat_id, "\n".join(lines), parse_mode="HTML")
            sent["teacher"] = True

        # Родителям — по одному сообщению на родителя (вдруг у него несколько детей)
        by_parent: dict[str, list] = {}
        for s, b in zip(students, blocks):
            tg = (s.parent_tg or "").strip()
            if tg:
                by_parent.setdefault(tg.lower().lstrip("@"), []).append(b)
        for parent_tg, pblocks in by_parent.items():
            chat = _parent_chat(parent_tg)
            if not chat:
                continue
            lines = [f"📈 <b>Отчёт за неделю</b> ({period})\n"]
            lines += [_fmt_block(b, with_money=True) for b in pblocks]
            send_message(chat, "\n".join(lines), parse_mode="HTML")
            sent["parents"] += 1
        return sent
    finally:
        db.close()


@celery_app.task
def send_all_weekly_digests():
    db = SessionLocal()
    try:
        users = db.query(User).filter(User.telegram_chat_id.isnot(None)).all()
        for u in users:
            send_user_digests(str(u.id))
    finally:
        db.close()
