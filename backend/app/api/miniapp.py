# app/api/miniapp.py — Telegram Mini App: лёгкий экран прямо в боте.
# initData проверяется по официальной схеме HMAC-SHA256, после чего
# Mini App работает с обычными /api-эндпоинтами по JWT.
import hashlib
import hmac
import json
from urllib.parse import parse_qsl

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.config import TELEGRAM_BOT_TOKEN
from app.database import SessionLocal
from app.models.user import User
from app.utils.security import create_access_token

router = APIRouter()


def _validate_init_data(init_data: str) -> dict:
    """Проверка подписи Telegram WebApp initData. Возвращает распарсенные поля."""
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    their_hash = pairs.pop("hash", "")
    data_check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", TELEGRAM_BOT_TOKEN.encode(), hashlib.sha256).digest()
    calc = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, their_hash):
        raise HTTPException(401, "Неверная подпись initData")
    return pairs


class MiniAuthIn(BaseModel):
    init_data: str


@router.post("/api/miniapp/auth")
def miniapp_auth(data: MiniAuthIn):
    pairs = _validate_init_data(data.init_data)
    tg_user = json.loads(pairs.get("user", "{}"))
    tg_id = str(tg_user.get("id", ""))
    if not tg_id:
        raise HTTPException(400, "Нет данных пользователя Telegram")
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.telegram_chat_id == tg_id).first()
        if not user:
            raise HTTPException(403, "Аккаунт не привязан: отправьте боту /link КОД из настроек сайта")
        return {"access_token": create_access_token(str(user.id)),
                "name": f"{user.first_name} {user.last_name}".strip()}
    finally:
        db.close()


_PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TutorCRM</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
  :root { --bg:#f4efe4; --surface:#fffdf6; --ink:#26221a; --muted:#7a7160;
          --border:#d8cfba; --acc:#b3402a; --green:#4a6b4f; }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--bg); color:var(--ink);
         font:15px system-ui,-apple-system,"Segoe UI",sans-serif; padding:14px; }
  h1 { font:700 22px Georgia,"PT Serif",serif; border-bottom:2px solid var(--ink);
       padding-bottom:6px; margin:4px 0 14px; }
  h2 { font:700 16px Georgia,"PT Serif",serif; margin:18px 0 8px; }
  .card { background:var(--surface); border:1px solid var(--ink); border-radius:4px;
          box-shadow:2px 2px 0 rgba(38,34,26,.55); padding:12px 14px; margin-bottom:10px; }
  .row { display:flex; align-items:center; gap:8px; padding:7px 0;
         border-bottom:1px dashed var(--border); }
  .row:last-child { border-bottom:none; }
  .grow { flex:1; }
  .muted { color:var(--muted); font-size:13px; }
  .btn { border:1px solid var(--ink); border-radius:3px; background:var(--surface);
         color:var(--ink); font:600 13px system-ui; padding:6px 10px; cursor:pointer;
         box-shadow:2px 2px 0 rgba(38,34,26,.45); }
  .btn:active { transform:translate(1px,1px); box-shadow:1px 1px 0 rgba(38,34,26,.45); }
  .btn-acc { background:var(--acc); color:#fff8ee; }
  .badge { border:1px solid currentColor; border-radius:2px; font-size:11px;
           font-weight:600; padding:2px 7px; }
  .b-green { color:var(--green); } .b-acc { color:var(--acc); } .b-muted { color:var(--muted); }
  .tabs { display:flex; gap:6px; margin-bottom:12px; }
  .tabs .btn.on { background:var(--acc); color:#fff8ee; }
  .err { color:var(--acc); }
  .stat { font:700 20px Georgia,serif; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
  select { width:100%; padding:8px; border:1px solid var(--ink); border-radius:3px;
           background:var(--surface); font:inherit; margin-bottom:10px; }
</style>
</head>
<body>
<h1>Tutor<span style="color:var(--acc)">CRM</span></h1>
<div id="app">Загрузка…</div>
<script>
const tg = window.Telegram && window.Telegram.WebApp;
const app = document.getElementById('app');
let token = null, view = 'today';

function esc(s){ return String(s ?? '').replace(/[&<>"]/g,
  c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

async function api(path, opts = {}) {
  const r = await fetch(path, { ...opts,
    headers: { 'Content-Type': 'application/json',
               'Authorization': 'Bearer ' + token, ...(opts.headers || {}) } });
  if (!r.ok) { const e = await r.json().catch(() => ({}));
    throw new Error(e.detail || ('Ошибка ' + r.status)); }
  return r.json();
}

async function boot() {
  try {
    if (!tg || !tg.initData) { app.innerHTML = '<p class="err">Откройте этот экран из Telegram-бота (кнопка «📱 Приложение»).</p>'; return; }
    tg.expand();
    const auth = await fetch('/api/miniapp/auth', { method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ init_data: tg.initData }) });
    const a = await auth.json();
    if (!auth.ok) { app.innerHTML = '<p class="err">' + esc(a.detail) + '</p>'; return; }
    token = a.access_token;
    render();
  } catch (e) { app.innerHTML = '<p class="err">' + esc(e.message) + '</p>'; }
}

function tabs() {
  return '<div class="tabs">' +
    ['today|📅 Занятия', 'stats|📊 Статистика', 'topics|📚 Темы'].map(t => {
      const [k, label] = t.split('|');
      return '<button class="btn' + (view === k ? ' on' : '') + '" onclick="go(\\'' + k + '\\')">' + label + '</button>';
    }).join('') + '</div>';
}
window.go = (v) => { view = v; render(); };

async function render() {
  try {
    if (view === 'today') return renderLessons();
    if (view === 'stats') return renderStats();
    if (view === 'topics') return renderTopics();
  } catch (e) { app.innerHTML = tabs() + '<p class="err">' + esc(e.message) + '</p>'; }
}

async function renderLessons() {
  const lessons = await api('/api/lessons/?start=2020-01-01&end=2100-01-01');
  const sts = await api('/api/students/');
  const nameOf = (id) => { const s = sts.find(x => x.id === id);
    return s ? (s.first_name + ' ' + (s.last_name || '')).trim() : ''; };
  const now = new Date().toISOString();
  const upcoming = lessons.filter(l => l.status === 'scheduled')
    .sort((a, b) => a.scheduled_time.localeCompare(b.scheduled_time)).slice(0, 20);
  const done = lessons.filter(l => l.status === 'conducted')
    .sort((a, b) => b.scheduled_time.localeCompare(a.scheduled_time)).slice(0, 5);
  const fmt = (iso) => new Date(iso).toLocaleString('ru-RU',
    { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
  let html = tabs() + '<h2>Ближайшие занятия</h2><div class="card">';
  if (!upcoming.length) html += '<p class="muted">Предстоящих занятий нет.</p>';
  for (const l of upcoming) {
    html += '<div class="row"><div class="grow"><b>' + esc(nameOf(l.student_id)) + '</b><br>' +
      '<span class="muted">' + fmt(l.scheduled_time) + ' · ' + (l.duration_minutes || 60) + ' мин</span></div>' +
      '<button class="btn btn-acc" onclick="conducted(\\'' + l.id + '\\')">Проведено</button></div>';
  }
  html += '</div><h2>Последние проведённые</h2><div class="card">';
  if (!done.length) html += '<p class="muted">Пока пусто.</p>';
  for (const l of done) {
    html += '<div class="row"><div class="grow">' + esc(nameOf(l.student_id)) +
      ' <span class="muted">' + fmt(l.scheduled_time) + '</span></div>' +
      (l.paid ? '<span class="badge b-green">оплачено</span>'
              : '<button class="btn" onclick="paid(\\'' + l.id + '\\')">Оплачено</button>') + '</div>';
  }
  app.innerHTML = html + '</div>';
}
window.conducted = async (id) => {
  await api('/api/lessons/' + id + '/status', { method: 'PATCH', body: JSON.stringify({ action: 'conducted' }) });
  render();
};
window.paid = async (id) => {
  await api('/api/lessons/' + id, { method: 'PATCH', body: JSON.stringify({ paid: true }) });
  render();
};

async function renderStats() {
  const d = await api('/api/stats/');
  const t = (k) => d.per_student.reduce((a, r) => a + r[k], 0);
  let html = tabs() + '<h2>Статистика</h2><div class="grid">' +
    '<div class="card"><div class="stat">' + t('lessons_conducted') + '</div><div class="muted">проведено</div></div>' +
    '<div class="card"><div class="stat">' + t('lessons_upcoming') + '</div><div class="muted">предстоит</div></div>' +
    '<div class="card"><div class="stat">' + t('earned') + ' ₽</div><div class="muted">начислено</div></div>' +
    '<div class="card"><div class="stat">' + t('debt') + ' ₽</div><div class="muted">к оплате</div></div></div>' +
    '<h2>По ученикам</h2><div class="card">';
  for (const s of d.per_student) {
    html += '<div class="row"><div class="grow"><b>' + esc(s.name) + '</b> ' +
      '<span class="muted">' + esc(s.subject) + '</span><br>' +
      '<span class="muted">✅ ' + s.lessons_conducted + ' · ⏳ ' + s.lessons_upcoming +
      (s.price ? ' · ' + s.price + ' ₽' : '') + '</span></div>' +
      (s.debt > 0 ? '<span class="badge b-acc">долг ' + s.debt + ' ₽</span>' : '') + '</div>';
  }
  app.innerHTML = html + '</div>';
}

async function renderTopics(studentId) {
  const sts = await api('/api/students/');
  if (!sts.length) { app.innerHTML = tabs() + '<p class="muted">Учеников нет.</p>'; return; }
  studentId = studentId || sts[0].id;
  const topics = await api('/api/students/' + studentId + '/topics');
  const done = topics.filter(t => t.done).length;
  const pct = topics.length ? Math.round(100 * done / topics.length) : 0;
  let html = tabs() + '<h2>Темы ЕГЭ/ОГЭ</h2>' +
    '<select onchange="go(\\'topics\\'); renderTopics(this.value)">';
  for (const s of sts) {
    html += '<option value="' + s.id + '"' + (s.id === studentId ? ' selected' : '') + '>' +
      esc(s.first_name + ' · ' + (s.subject || '—')) + '</option>';
  }
  html += '</select><div class="card"><p class="muted">Прогресс: ' + done + '/' + topics.length + ' — ' + pct + '%</p>';
  for (const t of topics) {
    html += '<div class="row"><div class="grow">' + esc(t.name) + '</div>' +
      '<button class="btn" onclick="toggleTopic(\\'' + studentId + '\\', \\'' + t.id + '\\', ' + (!t.done) + ')">' +
      (t.done ? '✅' : '▫️') + '</button></div>';
  }
  app.innerHTML = html + '</div>';
}
window.renderTopics = renderTopics;
window.toggleTopic = async (sid, tid, done) => {
  await api('/api/students/' + sid + '/topics/' + tid,
    { method: 'PATCH', body: JSON.stringify({ done }) });
  renderTopics(sid);
};

boot();
</script>
</body>
</html>"""


@router.get("/miniapp", response_class=HTMLResponse)
def miniapp_page():
    return _PAGE
