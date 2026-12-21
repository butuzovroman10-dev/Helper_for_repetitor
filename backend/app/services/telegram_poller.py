# app/services/telegram_poller.py
# Приём сообщений и нажатий кнопок бота (long polling) прямо в процессе веб-приложения.
# Работает без Celery и Redis: offset — в памяти; если Redis доступен, используется он
# (тогда карта username -> chat_id общая с Celery-задачами, и уведомления родителям работают).
import html
import threading
import time
from datetime import datetime, timedelta

import redis

from app.config import TELEGRAM_BOT_TOKEN, TELEGRAM_POLLER, REDIS_URL, PUBLIC_BASE_URL, BACKEND_PUBLIC_URL
from app.services.telegram import (
    send_message, edit_message, answer_callback, get_updates, webapp_keyboard,
)
from app.database import SessionLocal
from app.models.user import User
from app.models.student import Student
from app.models.lesson import Lesson, LessonStatus
from app.models.topic import StudentTopic

_OFFSET_KEY = "tg:offset"
_CHAT_MAP_KEY = "tg:chats"  # username -> chat_id (для уведомлений родителей)

_redis = None
try:
    _r = redis.Redis.from_url(REDIS_URL, socket_connect_timeout=1, socket_timeout=1)
    _r.ping()
    _redis = _r
except Exception:
    _redis = None

_state = {"offset": None}


def _get_offset():
    if _redis is not None:
        raw = _redis.get(_OFFSET_KEY)
        return int(raw) if raw else None
    return _state["offset"]


def _set_offset(value: int):
    if _redis is not None:
        try:
            _redis.set(_OFFSET_KEY, value)
        except Exception:
            pass
    _state["offset"] = value


def _remember_chat(username, chat_id: str):
    if not username:
        return
    if _redis is not None:
        try:
            _redis.hset(_CHAT_MAP_KEY, username.lower(), str(chat_id))
        except Exception:
            pass


def _esc(s) -> str:
    return html.escape(str(s or ""))


# ---------- Клавиатуры ----------

def _kb(rows: list[list[tuple[str, str]]]) -> dict:
    """rows: [[(text, callback), ...]] или (text, url) для ссылок."""
    inline = []
    for row in rows:
        buttons = []
        for text, data in row:
            if data.startswith("http"):
                buttons.append({"text": text, "url": data})
            else:
                buttons.append({"text": text, "callback_data": data})
        inline.append(buttons)
    return {"inline_keyboard": inline}


def _menu_kb() -> dict:
    kb = _kb([
        [("📅 Расписание", "sched"), ("📊 Статистика", "stats")],
        [("📚 Темы учеников", "topics"), ("🔗 Привязка", "linkinfo")],
        [("🌐 Открыть сайт", PUBLIC_BASE_URL)],
    ])
    # Telegram Mini App — быстрый экран прямо в боте
    kb["inline_keyboard"].insert(0, [
        {"text": "📱 Приложение", "web_app": {"url": f"{BACKEND_PUBLIC_URL}/miniapp"}},
    ])
    return kb


def _students_kb(user, prefix: str) -> tuple[str, dict] | None:
    """Клавиатура выбора ученика. prefix: 'stu' (статистика) или 'top' (темы)."""
    db = SessionLocal()
    try:
        students = db.query(Student).filter(Student.user_id == user.id).order_by(Student.first_name).all()
        if not students:
            return None, None
        rows = []
        for s in students:
            label = f"{s.first_name} · {s.subject or '—'}"
            rows.append([(label, f"{prefix}:{s.id}")])
        rows.append([("◀️ Назад", "menu")])
        return "", _kb(rows)
    finally:
        db.close()


# ---------- Экраны ----------

def _screen_menu(user) -> tuple[str, dict]:
    name = _esc(user.first_name) if user else ""
    text = (
        f"<b>📋 TutorCRM</b>\n"
        f"{name + ', добро пожаловать!' if name else 'Добро пожаловать!'}\n\n"
        "Что посмотрим?"
    )
    return text, _menu_kb()


def _screen_schedule(user) -> tuple[str, dict | None]:
    db = SessionLocal()
    try:
        now = datetime.now()
        week = now + timedelta(days=7)
        lessons = db.query(Lesson).filter(
            Lesson.user_id == user.id,
            Lesson.status == LessonStatus.scheduled,
            Lesson.scheduled_time >= now,
            Lesson.scheduled_time <= week,
        ).order_by(Lesson.scheduled_time).all()
        if not lessons:
            return "На ближайшие 7 дней занятий нет 🎉", _kb([[("◀️ Назад", "menu")]])
        lines = ["<b>📅 Расписание на 7 дней</b>\n"]
        last_day = None
        for l in lessons:
            s = l.student
            day = l.scheduled_time.strftime("%d.%m (%a)").replace("Mon", "Пн").replace("Tue", "Вт") \
                .replace("Wed", "Ср").replace("Thu", "Чт").replace("Fri", "Пт") \
                .replace("Sat", "Сб").replace("Sun", "Вс")
            if day != last_day:
                lines.append(f"\n<b>{day}</b>")
                last_day = day
            name = _esc(f"{s.first_name} {s.last_name or ''}".strip())
            lines.append(f"🕐 {l.scheduled_time.strftime('%H:%M')} — {name} · {_esc(s.subject or '')}")
        lines.append("")
        lines.append(f"Всего: {len(lessons)} занятий")
        return "\n".join(lines), _kb([[("◀️ Назад", "menu")]])
    finally:
        db.close()


def _screen_stats_overview(user) -> tuple[str, dict]:
    db = SessionLocal()
    try:
        students = db.query(Student).filter(Student.user_id == user.id).all()
        if not students:
            return "Учеников пока нет. Добавьте их на сайте.", _kb([[("◀️ Назад", "menu")]])
        by_subject: dict[str, dict] = {}
        for s in students:
            agg = by_subject.setdefault(s.subject or "—", {
                "students": 0, "total": 0, "done": 0, "upcoming": 0, "minutes": 0})
            agg["students"] += 1
            lessons = db.query(Lesson).filter(Lesson.student_id == s.id).all()
            agg["total"] += len(lessons)
            agg["done"] += sum(1 for l in lessons if l.status == LessonStatus.conducted)
            agg["upcoming"] += sum(1 for l in lessons if l.status == LessonStatus.scheduled)
            agg["minutes"] += sum(l.duration_minutes or 0 for l in lessons
                                  if l.status == LessonStatus.conducted)
        lines = ["<b>📊 Статистика по предметам</b>\n"]
        for subj, a in sorted(by_subject.items()):
            lines.append(
                f"📘 <b>{_esc(subj)}</b> — {a['students']} учен.\n"
                f"   проведено {a['done']} · предстоит {a['upcoming']} · "
                f"{a['minutes'] // 60} ч {a['minutes'] % 60:02d} мин")
        lines.append("\nДетали по ученику — выберите:")
        _, kb = _students_kb(user, "stu")
        return "\n".join(lines), kb or _kb([[("◀️ Назад", "menu")]])
    finally:
        db.close()


def _screen_student_stats(user, student_id: str) -> tuple[str, dict | None]:
    db = SessionLocal()
    try:
        s = db.query(Student).filter(Student.id == student_id, Student.user_id == user.id).first()
        if not s:
            return None, None
        lessons = db.query(Lesson).filter(Lesson.student_id == s.id).all()
        done = sum(1 for l in lessons if l.status == LessonStatus.conducted)
        upcoming = sum(1 for l in lessons if l.status == LessonStatus.scheduled)
        cancelled = sum(1 for l in lessons if l.status in (
            LessonStatus.cancelled_teacher, LessonStatus.cancelled_student, LessonStatus.missed_teacher))
        minutes = sum(l.duration_minutes or 0 for l in lessons if l.status == LessonStatus.conducted)
        topics = db.query(StudentTopic).filter(StudentTopic.student_id == s.id).all()
        t_done = sum(1 for t in topics if t.done)
        pct = round(100 * t_done / len(topics)) if topics else 0
        bar = "🟩" * round(pct / 10) + "⬜" * (10 - round(pct / 10))
        grade = f", {s.grade} класс" if s.grade else ""
        text = (
            f"<b>📊 {_esc(s.first_name)} {_esc(s.last_name or '')}</b>\n"
            f"{_esc(s.subject or '')}{grade}\n\n"
            f"Занятий: {len(lessons)}\n"
            f"  ✅ проведено: {done} ({minutes // 60} ч {minutes % 60:02d} мин)\n"
            f"  ⏳ предстоит: {upcoming}\n"
            f"  ❌ отменено/пропущено: {cancelled}\n\n"
            f"Темы: {t_done} из {len(topics)} — {pct}%\n{bar}"
        )
        kb = _kb([[("📚 Темы ученика", f"top:{s.id}")], [("◀️ К статистике", "stats")]])
        return text, kb
    finally:
        db.close()


def _screen_topics(user, student_id: str) -> tuple[str, dict | None]:
    db = SessionLocal()
    try:
        s = db.query(Student).filter(Student.id == student_id, Student.user_id == user.id).first()
        if not s:
            return None, None
        topics = db.query(StudentTopic).filter(StudentTopic.student_id == s.id)\
            .order_by(StudentTopic.sort, StudentTopic.name).all()
        t_done = sum(1 for t in topics if t.done)
        pct = round(100 * t_done / len(topics)) if topics else 0
        bar = "🟩" * round(pct / 10) + "⬜" * (10 - round(pct / 10))
        exam = {"ege": "ЕГЭ", "oge": "ОГЭ"}.get(topics[0].source, "") if topics else ""
        text = f"<b>📚 {_esc(s.first_name)} · {_esc(s.subject or '')}</b> {exam}\n" \
               f"Прогресс: {t_done}/{len(topics)} — {pct}%\n{bar}\n"
        if not topics:
            text += "\nЧек-лист пуст. Укажите класс и предмет на сайте — темы появятся автоматически."
        else:
            text += "\nНажимайте на тему, чтобы отметить пройденной/снять отметку:"
        kb_rows = []
        for t in topics:
            mark = "✅" if t.done else "▫️"
            label = t.name if len(t.name) <= 40 else t.name[:37] + "…"
            kb_rows.append([(f"{mark} {label}", f"tg:{t.id}")])
        kb_rows.append([("📊 Статистика ученика", f"stu:{s.id}")])
        kb_rows.append([("◀️ Назад", "topics")])
        return text, _kb(kb_rows)
    finally:
        db.close()


def _screen_topics_menu(user) -> tuple[str, dict]:
    db = SessionLocal()
    try:
        students = db.query(Student).filter(Student.user_id == user.id).order_by(Student.first_name).all()
        if not students:
            return "Учеников пока нет.", _kb([[("◀️ Назад", "menu")]])
        lines = ["<b>📚 Темы ЕГЭ/ОГЭ</b>\n"]
        rows = []
        for s in students:
            topics = db.query(StudentTopic).filter(StudentTopic.student_id == s.id).all()
            t_done = sum(1 for t in topics if t.done)
            pct = round(100 * t_done / len(topics)) if topics else 0
            bar = "🟩" * round(pct / 10) + "⬜" * (10 - round(pct / 10))
            lines.append(f"{bar} <b>{_esc(s.first_name)}</b> · {_esc(s.subject or '')} — {pct}%")
            rows.append([(f"{s.first_name} · {s.subject or '—'}", f"top:{s.id}")])
        rows.append([("◀️ Назад", "menu")])
        return "\n".join(lines), _kb(rows)
    finally:
        db.close()


def _screen_link_info(user) -> tuple[str, dict]:
    if user and user.telegram_chat_id:
        text = "<b>🔗 Привязка</b>\nАккаунт привязан ✅\nУведомления о занятиях приходят сюда."
    else:
        text = ("<b>🔗 Привязка</b>\nАккаунт не привязан.\n"
                "Откройте «Настройки» на сайте, нажмите «Сгенерировать код» "
                "и отправьте мне команду:\n/link ВАШ_КОД")
    return text, _kb([[("◀️ Назад", "menu")]])


# ---------- Обработка ----------

def _find_user_by_chat(db, chat_id: str):
    return db.query(User).filter(User.telegram_chat_id == str(chat_id)).first()


def _handle_message(text: str, chat_id: str, username: str = None):
    _remember_chat(username, chat_id)
    db = SessionLocal()
    try:
        if text.startswith("/start"):
            user = _find_user_by_chat(db, chat_id)
            body, kb = _screen_menu(user)
            extra = "\n\n<i>Аккаунт не привязан — отправьте /link КОД из настроек сайта.</i>" if not user else ""
            send_message(chat_id, body + extra, parse_mode="HTML", reply_markup=kb)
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
                send_message(chat_id,
                    f"Готово, {_esc(user.first_name)}! Аккаунт привязан ✅",
                    parse_mode="HTML", reply_markup=_menu_kb())
            else:
                send_message(chat_id, "Код не найден. Получите новый код в настройках сайта.")
            return

        if text.startswith("/menu") or text.startswith("/stats") or text.startswith("/schedule") \
                or text.startswith("/topics") or text == "Меню":
            user = _find_user_by_chat(db, chat_id)
            if not user:
                send_message(chat_id,
                    "Сначала привяжите аккаунт: /link КОД из настроек сайта.")
                return
            if text.startswith("/schedule"):
                body, kb = _screen_schedule(user)
            elif text.startswith("/topics"):
                body, kb = _screen_topics_menu(user)
            elif text.startswith("/stats"):
                body, kb = _screen_stats_overview(user)
            else:
                body, kb = _screen_menu(user)
            send_message(chat_id, body, parse_mode="HTML", reply_markup=kb)
            return

        # Любое другое сообщение — показываем меню
        user = _find_user_by_chat(db, chat_id)
        if user:
            body, kb = _screen_menu(user)
            send_message(chat_id, body, parse_mode="HTML", reply_markup=kb)
        else:
            send_message(chat_id,
                "Команды:\n/start — меню\n/link КОД — привязка аккаунта")
    finally:
        db.close()


def _handle_callback(query: dict):
    data = query.get("data") or ""
    msg = query.get("message") or {}
    chat_id = str(msg.get("chat", {}).get("id"))
    message_id = msg.get("message_id")
    answer_callback(query.get("id"))

    db = SessionLocal()
    try:
        user = _find_user_by_chat(db, chat_id)
        if not user:
            send_message(chat_id,
                "Сначала привяжите аккаунт: /link КОД из настроек сайта.")
            return

        if data == "menu":
            body, kb = _screen_menu(user)
        elif data == "sched":
            body, kb = _screen_schedule(user)
        elif data == "stats":
            body, kb = _screen_stats_overview(user)
        elif data == "topics":
            body, kb = _screen_topics_menu(user)
        elif data == "linkinfo":
            body, kb = _screen_link_info(user)
        elif data.startswith("stu:"):
            result = _screen_student_stats(user, data[4:])
            if not result[0]:
                body, kb = "Ученик не найден.", _kb([[("◀️ Назад", "stats")]])
            else:
                body, kb = result
        elif data.startswith("top:"):
            result = _screen_topics(user, data[4:])
            if not result[0]:
                body, kb = "Ученик не найден.", _kb([[("◀️ Назад", "topics")]])
            else:
                body, kb = result
        elif data.startswith("tg:"):
            # Переключение отметки «тема пройдена»
            topic = db.query(StudentTopic).filter(StudentTopic.id == data[3:]).first()
            if topic:
                student = db.query(Student).filter(
                    Student.id == topic.student_id, Student.user_id == user.id).first()
                if student:
                    topic.done = not topic.done
                    db.commit()
                    body, kb = _screen_topics(user, str(student.id))
                else:
                    body, kb = "Тема не найдена.", _kb([[("◀️ Назад", "topics")]])
            else:
                body, kb = "Тема не найдена.", _kb([[("◀️ Назад", "topics")]])
        else:
            body, kb = _screen_menu(user)

        if message_id:
            edit_message(chat_id, message_id, body, parse_mode="HTML", reply_markup=kb)
        else:
            send_message(chat_id, body, parse_mode="HTML", reply_markup=kb)
    finally:
        db.close()


def _loop():
    print(f"Telegram poller: started (redis={'yes' if _redis is not None else 'no'})")
    while True:
        try:
            updates = get_updates(_get_offset())
            for upd in updates:
                _set_offset(upd["update_id"] + 1)
                if upd.get("callback_query"):
                    try:
                        _handle_callback(upd["callback_query"])
                    except Exception as e:
                        print(f"TG callback error: {e}")
                    continue
                msg = upd.get("message") or {}
                text = (msg.get("text") or "").strip()
                chat_id = msg.get("chat", {}).get("id")
                username = (msg.get("from") or {}).get("username")
                if text and chat_id:
                    try:
                        _handle_message(text, str(chat_id), username)
                    except Exception as e:
                        print(f"TG handle error: {e}")
        except Exception as e:
            print(f"TG poll loop error: {e}")
        time.sleep(1)


def start_poller():
    if not TELEGRAM_POLLER:
        print("Telegram poller: пропущен (TELEGRAM_POLLER=0 — продакшен-режим, поллит Celery-воркер)")
        return
    if not TELEGRAM_BOT_TOKEN:
        print("Telegram poller: пропущен (нет TELEGRAM_BOT_TOKEN)")
        return
    threading.Thread(target=_loop, daemon=True, name="tg-poller").start()
