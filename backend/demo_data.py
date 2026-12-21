# Наполняет демо-аккаунт данными, похожими на скриншот пользователя.
import json
import time
import urllib.request
import urllib.error

BASE = "http://localhost:8000"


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


s, r = req("POST", "/auth/login", {"email": "demo@tutormail.ru", "password": "demo12345"})
if s != 200:
    s, r = req("POST", "/auth/register", {
        "email": "demo@tutormail.ru", "password": "demo12345",
        "first_name": "Демо", "last_name": "Преподаватель"})
token = r["access_token"]

# Окна преподавателя: Пн, Ср, Чт, Пт вечер + Вс день
for dow, start, end in [(0, "16:00", "21:00"), (2, "16:00", "22:00"),
                        (3, "16:00", "22:00"), (4, "17:00", "21:00"),
                        (6, "12:00", "13:00"), (6, "17:00", "18:00")]:
    req("POST", "/api/availability/", {"day_of_week": dow, "start_time": start, "end_time": end}, token)

existing = {f'{s["first_name"]}|{s.get("subject") or ""}': s for s in req("GET", "/api/students/", token=token)[1]}

def ensure_student(name, last, subject, grade=None, parent_tg=""):
    key = f"{name}|{subject}"
    payload = {"first_name": name, "last_name": last, "subject": subject, "grade": grade, "parent_tg": parent_tg}
    if key in existing:
        sid = existing[key]["id"]
        req("PUT", f"/api/students/{sid}", payload, token)  # обновляем класс/предмет
        return sid
    s, st = req("POST", "/api/students/", payload, token)
    return st["id"]

plan = [
    ("Даня", "10кл", "физика", 10, [(0, "18:30", "19:30"), (3, "18:00", "20:00"), (4, "18:00", "19:00")], 3),
    ("Рома", "10кл", "физика", 10, [(3, "17:30", "19:00"), (4, "19:00", "20:00")], 2),
    ("Георгий", "8кл", "математика", 8, [(6, "12:00", "13:00"), (3, "21:00", "22:00")], 2),
    ("Булат", "11кл", "эге физика", 11, [(6, "17:00", "18:00")], 1),
]

for name, last, subject, grade, windows, per_week in plan:
    sid = ensure_student(name, last, subject, grade, "@mama_" + name.lower())
    for dow, start, end in windows:
        req("POST", f"/api/availability/students/{sid}",
            {"day_of_week": dow, "start_time": start, "end_time": end}, token)
    s, lessons = req("POST", "/api/schedule/generate", {
        "student_id": sid, "weeks": 1, "lessons_per_week": per_week, "duration_minutes": 60}, token)
    print(name, "->", [l["scheduled_time"] for l in lessons])

print("TOKEN:", token)
