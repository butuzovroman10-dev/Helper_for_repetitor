import json
import time
import urllib.request
import urllib.error

BASE = "http://localhost:8000"
EMAIL = f"test{int(time.time())}@example.com"


def req(method, path, data=None, token=None):
    body = json.dumps(data).encode() if data is not None else None
    r = urllib.request.Request(BASE + path, data=body, method=method)
    r.add_header("Content-Type", "application/json")
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


ok = lambda name, cond: print(("PASS" if cond else "FAIL"), name)

# 1. Регистрация
s, r = req("POST", "/auth/register", {
    "email": EMAIL, "password": "secret123",
    "first_name": "Тест", "last_name": "Тьютор", "consent": True})
ok("register", s == 200 and "access_token" in r)
token = r.get("access_token")

# 2. Профиль
s, r = req("GET", "/api/profile/", token=token)
ok("profile", s == 200 and r["email"] == EMAIL and r["telegram_connected"] is False)

# 3. Окна преподавателя: Пн и Ср 16:00–20:00
s1, _ = req("POST", "/api/availability/", {"day_of_week": 0, "start_time": "16:00", "end_time": "20:00"}, token)
s2, _ = req("POST", "/api/availability/", {"day_of_week": 2, "start_time": "16:00", "end_time": "20:00"}, token)
s3, r = req("GET", "/api/availability/", token=token)
ok("teacher windows", s1 == 200 and s2 == 200 and s3 == 200 and len(r) == 2)

# 3a. Невалидное окно (начало позже конца)
s, _ = req("POST", "/api/availability/", {"day_of_week": 1, "start_time": "20:00", "end_time": "18:00"}, token)
ok("invalid window rejected", s == 400)

# 4. Ученик
s, st = req("POST", "/api/students/", {
    "first_name": "Иван", "last_name": "Петров", "subject": "Математика"}, token)
ok("create student", s == 200)
sid = st["id"]

# 5. Окна ученика: Пн 17:00–19:00 (пересечение с учителем = 17:00–19:00)
s, _ = req("POST", f"/api/availability/students/{sid}",
           {"day_of_week": 0, "start_time": "17:00", "end_time": "19:00"}, token)
ok("student window", s == 200)

# 6. Автопланировщик: 3 недели, 1 занятие в неделю
s, lessons = req("POST", "/api/schedule/generate", {
    "student_id": sid, "weeks": 3, "lessons_per_week": 1, "duration_minutes": 60}, token)
ok("generate schedule", s == 200 and len(lessons) == 3)
times = [l["scheduled_time"] for l in lessons]
ok("slots in intersection (17:00-19:00)",
   all(t[11:16] >= "17:00" and t[11:16] <= "18:00" for t in times))
ok("recurrence numbering", lessons[0]["recurrence_index"] == 1 and lessons[-1]["recurrence_total"] == 3)

# 7. Ссылка для переноса
s, link = req("POST", f"/api/students/{sid}/reschedule-link", token=token)
ok("reschedule link", s == 200 and link["path"].startswith("/reschedule/"))
pub_token = link["token"]

# 8. Публичный доступ
s, info = req("GET", f"/api/public/students/{pub_token}")
ok("public student", s == 200 and info["first_name"] == "Иван")
s, pub_lessons = req("GET", f"/api/public/students/{pub_token}/lessons")
ok("public lessons", s == 200 and len(pub_lessons) >= 3)

# 9. Слоты для переноса первого занятия
lid = pub_lessons[0]["id"]
s, slots = req("GET", f"/api/public/students/{pub_token}/slots?lesson_id={lid}")
ok("propose slots", s == 200 and len(slots) > 0, )

# 10. Перенос занятия
s, moved = req("POST", "/api/public/reschedule",
               {"token": pub_token, "lesson_id": lid, "new_time": slots[0]})
ok("reschedule", s == 200 and moved["scheduled_time"] == slots[0])

# 10a. Перенос в занятое/чужое время — должен отклониться
s, _ = req("POST", "/api/public/reschedule",
           {"token": pub_token, "lesson_id": pub_lessons[1]["id"],
            "new_time": moved["scheduled_time"]})
ok("double-booking rejected", s == 400)

# 11. Неверный токен — 404
s, _ = req("GET", "/api/public/students/invalid-token-123")
ok("invalid token rejected", s == 404)

# 12. Код привязки Telegram
s, r = req("POST", "/api/profile/telegram/code", token=token)
ok("telegram code", s == 200 and len(r["code"]) == 8)

# 13. Защита: без токена нет доступа
s, _ = req("GET", "/api/students/")
ok("auth required", s == 401)

# 14. Независимость данных: другой пользователь не видит ученика
s, r2 = req("POST", "/auth/register", {
    "email": f"other{int(time.time())}@example.com", "password": "secret123",
    "first_name": "Другой", "last_name": "Пользователь", "consent": True})
token2 = r2.get("access_token")
s, r = req("GET", f"/api/students/{sid}", token=token2)
ok("foreign student hidden", s == 404)

# 15. Календарь: изменение длительности блока
lid2 = pub_lessons[1]["id"]
s, r = req("PATCH", f"/api/lessons/{lid2}", {"duration_minutes": 90}, token)
ok("calendar resize", s == 200 and r["duration_minutes"] == 90)

# 16. Календарь: перенос блока на час позже
from datetime import datetime, timedelta
new_start = (datetime.fromisoformat(pub_lessons[1]["scheduled_time"]) + timedelta(hours=1)).isoformat()
s, r = req("PATCH", f"/api/lessons/{lid2}", {"scheduled_time": new_start}, token)
ok("calendar move", s == 200 and r["scheduled_time"] == new_start)

# 17. Календарь: перенос в прошлое отклоняется
s, _ = req("PATCH", f"/api/lessons/{lid2}", {"scheduled_time": "2020-01-01T10:00:00"}, token)
ok("past rejected", s == 400)

# 18. Telegram родителя сохраняется
s, r = req("PUT", f"/api/students/{sid}", {
    "first_name": "Иван", "last_name": "Петров", "subject": "Математика",
    "parent_tg": "@mama_ivanova"}, token)
ok("parent_tg saved", s == 200 and r["parent_tg"] == "@mama_ivanova")

# 19. PATCH окна доступности (перенос блока в сетке окон)
s, r = req("GET", "/api/availability/", token=token)
wid = r[0]["id"]
s, r = req("PATCH", f"/api/availability/{wid}",
           {"day_of_week": 4, "start_time": "15:00", "end_time": "18:00"}, token)
ok("window patch", s == 200 and r["day_of_week"] == 4 and r["end_time"].startswith("18:00"))

# 20. PATCH с некорректным временем отклоняется
s, _ = req("PATCH", f"/api/availability/{wid}", {"start_time": "20:00", "end_time": "18:00"}, token)
ok("window patch invalid rejected", s == 400)

# 21. Класс ученика + автосид тем ЕГЭ (10 класс, математика)
s, r = req("PUT", f"/api/students/{sid}", {
    "first_name": "Иван", "last_name": "Петров", "subject": "Математика", "grade": 10}, token)
ok("grade saved", s == 200 and r["grade"] == 10)
s, topics = req("GET", f"/api/students/{sid}/topics", token=token)
ok("ege topics seeded", s == 200 and len(topics) > 10 and all(t["source"] == "ege" for t in topics))

# 22. Переключение темы и кастомная тема
tid = topics[0]["id"]
s, r = req("PATCH", f"/api/students/{sid}/topics/{tid}", {"done": True}, token)
ok("topic toggle", s == 200 and r["done"] is True)
s, r = req("POST", f"/api/students/{sid}/topics", {"name": "Разбор пробника"}, token)
ok("custom topic", s == 200 and r["source"] == "custom")

# 23. ОГЭ для 9 класса
s, st9 = req("POST", "/api/students/", {
    "first_name": "Оля", "subject": "физика", "grade": 9}, token)
s, t9 = req("GET", f"/api/students/{st9['id']}/topics", token=token)
ok("oge topics for grade 9", s == 200 and len(t9) > 5 and all(t["source"] == "oge" for t in t9))

# 24. Статистика по ученику и предмету
s, r = req("GET", "/api/stats/", token=token)
row = next((x for x in r["per_student"] if x["student_id"] == sid), None)
subj = next((x for x in r["per_subject"] if x["subject"] == "Математика"), None)
ok("stats per student", s == 200 and row and row["lessons_total"] >= 3 and row["topics_done"] >= 1)
ok("stats per subject", subj is not None and subj["students"] >= 1 and subj["topics_total"] > 10)

# 25. Правила переноса: запрет позднего переноса (меньше N часов до урока)
# (перенос «в своё же время» — валидный слот, исключающий сам урок;
#  окно понедельника заново, т.к. тест 19 переехал на пятницу)
req("POST", "/api/availability/", {"day_of_week": 0, "start_time": "16:00", "end_time": "20:00"}, token)
s, r = req("PUT", "/api/profile/reschedule-rules?min_notice_hours=720", token=token)
ok("rules saved", s == 200 and r["min_notice_hours"] == 720)
lid3 = pub_lessons[2]["id"]
own_time = pub_lessons[2]["scheduled_time"]
s, _ = req("POST", "/api/public/reschedule",
           {"token": pub_token, "lesson_id": lid3, "new_time": own_time})
ok("late reschedule rejected", s == 400)

# 26. Лимит переносов в месяц (в этом месяце уже был 1 перенос — тест 10)
req("PUT", "/api/profile/reschedule-rules?min_notice_hours=0&max_per_month=1", token=token)
s, _ = req("POST", "/api/public/reschedule",
           {"token": pub_token, "lesson_id": lid3, "new_time": own_time})
ok("monthly limit rejected", s == 400)
req("PUT", "/api/profile/reschedule-rules?max_per_month=8", token=token)
s, r = req("POST", "/api/public/reschedule",
           {"token": pub_token, "lesson_id": lid3, "new_time": own_time})
ok("reschedule after rules ok", s == 200)

# 27. Деньги: цена в карточке + статус оплаты урока
s, r = req("PUT", f"/api/students/{sid}", {
    "first_name": "Иван", "last_name": "Петров", "subject": "Математика",
    "grade": 10, "price": 1500}, token)
ok("price saved", s == 200 and r["price"] == 1500)
s, r = req("PATCH", f"/api/lessons/{pub_lessons[0]['id']}", {"paid": True}, token)
ok("lesson paid", s == 200 and r["paid"] is True)
s, r = req("PATCH", f"/api/lessons/{pub_lessons[0]['id']}/status", {"action": "conducted"}, token)
ok("lesson conducted", s == 200 and r["status"] == "conducted")
s, r = req("GET", "/api/stats/", token=token)
row = next((x for x in r["per_student"] if x["student_id"] == sid), None)
ok("money in stats", s == 200 and row and row["price"] == 1500
   and row["earned"] >= 1500 and row["debt"] == 0)

# 28. Недельная сводка (отправка не падает без привязанного чата)
s, r = req("POST", "/api/profile/digest", token=token)
ok("digest endpoint", s == 200 and r["status"] == "ok")

# 29. Регистрация без согласия на обработку ПДн отклоняется
s, _ = req("POST", "/auth/register", {
    "email": f"noconsent{int(time.time())}@example.com", "password": "secret123",
    "first_name": "Без", "last_name": "Согласия"})
ok("register without consent rejected", s == 400)

# 30. Мультипреподаватель: организатор, приглашение, статистика штата
s, r3 = req("POST", "/auth/register", {
    "email": f"org{int(time.time())}@example.com", "password": "secret123",
    "first_name": "Ольга", "last_name": "Директор", "is_organizer": True, "consent": True})
org_token = r3.get("access_token")
s, r = req("POST", "/api/organizer/invite-code", token=org_token)
ok("org invite code", s == 200 and r["invite_code"].startswith("ORG-"))
invite = r["invite_code"]
s, r = req("POST", f"/api/organizer/join?code={invite}", token=token)
ok("teacher joined org", s == 200 and r["status"] == "ok")
s, r = req("GET", "/api/organizer/teachers", token=org_token)
row = next((t for t in r["teachers"] if t["email"] == EMAIL), None)
ok("org staff stats", s == 200 and row and row["students"] >= 2
   and row["earned"] >= 1500 and r["totals"]["students"] >= 2)
s, r = req("GET", f"/api/organizer/teachers/{row['teacher_id']}", token=org_token)
ok("org teacher detail", s == 200 and len(r["per_student"]) >= 2)
s, r = req("GET", "/api/organizer/teachers", token=token2)
ok("non-organizer forbidden", s == 403)

# 31. Приглашение с неверным кодом отклоняется
s, _ = req("POST", "/api/organizer/join?code=ORG-WRONG", token=token2)
ok("wrong invite rejected", s == 404)

# 32. Админ-панель: обычному пользователю запрещено
s, _ = req("GET", "/api/admin/overview", token=token)
ok("admin forbidden for user", s == 403)

# 33. ЮKassa: без ключей — понятная 503
s, _ = req("POST", f"/api/payments/?student_id={sid}", token=token)
ok("yookassa not configured", s == 503)

# 34. Файрвол: security-заголовки на ответах
import urllib.request as _u
with _u.urlopen(BASE + "/api/public/students/" + pub_token) as resp:
    ok("security headers", resp.headers.get("X-Content-Type-Options") == "nosniff"
       and resp.headers.get("X-Frame-Options") == "DENY")

# 35. Отвязка преподавателя и самоудаление аккаунта (152-ФЗ)
s, r = req("DELETE", f"/api/organizer/teachers/{row['teacher_id']}", token=org_token)
ok("detach teacher", s == 200)
s, r = req("GET", "/api/organizer/teachers", token=org_token)
ok("staff empty after detach", s == 200 and len(r["teachers"]) == 0)
s, r = req("DELETE", "/api/profile/", token=token2)
ok("self delete account", s == 200)
s, _ = req("GET", "/api/profile/", token=token2)
ok("deleted account unauthorized", s == 401)

print("DONE")
