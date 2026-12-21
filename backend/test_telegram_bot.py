# Тест логики Telegram-бота без реального Bot API:
# подменяем get_updates/send_message и Redis, проверяем /link и уведомления родителю.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sent = []  # перехваченные send_message(chat_id, text)


class FakeRedis:
    def __init__(self):
        self.store = {}
        self.hashes = {}

    def get(self, k):
        return self.store.get(k)

    def set(self, k, v):
        self.store[k] = str(v).encode() if isinstance(v, int) else str(v).encode()

    def hset(self, name, key, value):
        self.hashes.setdefault(name, {})[key] = value

    def hget(self, name, key):
        v = self.hashes.get(name, {}).get(key)
        return v.encode() if isinstance(v, str) else v


fake = FakeRedis()

# --- Подмена до импорта задач ---
import app.tasks.telegram_tasks as tt
import app.tasks.reminders as rem

tt._redis = fake
rem._redis = fake
tt.TELEGRAM_BOT_TOKEN = "FAKE-TOKEN-FOR-TESTS"  # иначе poll-задача выходит молча

updates = []
tt.get_updates = lambda offset=None, timeout=25: updates
tt.send_message = lambda chat_id, text: sent.append((chat_id, text))
rem.send_message = lambda chat_id, text: sent.append((chat_id, text))

from app.database import SessionLocal
from app.models.user import User

db = SessionLocal()
user = db.query(User).filter(User.email.like("bot-test%")).first()
if not user:
    user = User(email=f"bot-test{os.getpid()}@example.com", password_hash="x",
                first_name="Бот", last_name="Тест")
    db.add(user)
    db.commit()
    db.refresh(user)

user.telegram_link_code = "ABCD2345"
db.commit()
uid = str(user.id)

# 1. Привязка по коду
updates.append({"update_id": 900001, "message": {
    "text": "/link ABCD2345", "chat": {"id": 555001},
    "from": {"username": "Papa_Ivanov"}}})
tt.poll_telegram_updates.run()
db.refresh(user)
ok1 = user.telegram_chat_id == "555001"
print("PASS" if ok1 else "FAIL", "bot /link binds chat")

# 2. Username записан в карту (для уведомлений родителей)
ok2 = fake.hashes.get("tg:chats", {}).get("papa_ivanov") == "555001"
print("PASS" if ok2 else "FAIL", "username chat map stored")

# 3. Неверный код → бот отвечает ошибкой
updates.append({"update_id": 900002, "message": {
    "text": "/link WRONG999", "chat": {"id": 555002}, "from": {"username": None}}})
tt.poll_telegram_updates.run()
ok3 = any("Код не найден" in t for _, t in sent)
print("PASS" if ok3 else "FAIL", "unknown code rejected")

# 4. Уведомление родителю о переносе (по карте username -> chat_id)
from app.models.lesson import Lesson
from app.models.student import Student

student = db.query(Student).filter(Student.user_id == user.id).first()
if not student:
    student = Student(user_id=user.id, first_name="Ребёнок", parent_tg="@papa_ivanov")
    db.add(student)
    db.commit()
    db.refresh(student)
student.parent_tg = "@papa_ivanov"
db.commit()

lesson = Lesson(student_id=student.id, user_id=user.id,
                scheduled_time="2030-01-07 18:00", duration_minutes=60)
db.add(lesson)
db.commit()
db.refresh(lesson)

sent.clear()
user.telegram_chat_id = None  # только родитель должен получить
db.commit()
rem.notify_lesson_rescheduled.run(uid, str(lesson.id), "01.01.2030 17:00")
ok4 = any(c == "555001" and "Перенос занятия" in t for c, t in sent)
print("PASS" if ok4 else "FAIL", "parent notified on reschedule")

db.close()
print("DONE")
