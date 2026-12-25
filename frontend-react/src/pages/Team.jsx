import { useState, useEffect } from 'react';
import { api } from '../api.js';

const fmtHours = (mins) => `${Math.floor(mins / 60)} ч ${String(mins % 60).padStart(2, '0')} мин`;

function TeacherCard({ t, onDetach }) {
  const [open, setOpen] = useState(false);
  const [detail, setDetail] = useState(null);

  const toggle = async () => {
    if (!open && !detail) {
      try { setDetail(await api.get(`/api/organizer/teachers/${t.teacher_id}`)); }
      catch { /* оставим сводку */ }
    }
    setOpen(!open);
  };

  return (
    <div className="card">
      <div className="stat-row-head" style={{ cursor: 'pointer' }} onClick={toggle}>
        <b>👤 {t.name}</b>
        <span className="muted">{t.email} {t.telegram_connected ? '· TG ✅' : ''}</span>
      </div>
      <div className="stat-chips">
        <span className="chip">👥 {t.students} учеников</span>
        <span className="chip">✅ {t.lessons_conducted} проведено</span>
        <span className="chip">⏳ {t.lessons_upcoming} предстоит</span>
        <span className="chip">❌ {t.lessons_cancelled} отменено</span>
        <span className="chip">🕒 {fmtHours(t.minutes_conducted)}</span>
        <span className="chip">💰 {t.earned} ₽</span>
        {t.debt > 0 && <span className="chip chip-warn">⚠️ долг {t.debt} ₽</span>}
      </div>
      {open && (
        <div style={{ marginTop: 12 }}>
          {t.per_subject.map((s) => (
            <div key={s.subject} className="stat-chips" style={{ marginBottom: 6 }}>
              <b>📘 {s.subject || '—'}</b>
              <span className="chip">{s.students} уч.</span>
              <span className="chip">✅ {s.lessons_conducted}</span>
              <span className="chip">🕒 {fmtHours(s.minutes_conducted)}</span>
              <span className="chip">💰 {s.earned} ₽</span>
            </div>
          ))}
          {detail && detail.per_student.length > 0 && (
            <table className="table" style={{ marginTop: 8 }}>
              <thead><tr><th>Ученик</th><th>Предмет</th><th>Проведено</th><th>Начислено</th><th>Долг</th></tr></thead>
              <tbody>
                {detail.per_student.map((s) => (
                  <tr key={s.student_id}>
                    <td>{s.name}</td>
                    <td>{s.subject}{s.grade ? `, ${s.grade} кл.` : ''}</td>
                    <td>{s.lessons_conducted}</td>
                    <td>{s.earned} ₽</td>
                    <td>{s.debt > 0 ? `${s.debt} ₽` : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <button className="btn btn-ghost" style={{ marginTop: 8 }}
                  onClick={() => onDetach(t.teacher_id)}>
            Отвязать от штата
          </button>
        </div>
      )}
    </div>
  );
}

export default function Team() {
  const [profile, setProfile] = useState(null);
  const [staff, setStaff] = useState(null);
  const [error, setError] = useState('');
  const [code, setCode] = useState('');
  const [msg, setMsg] = useState('');

  const load = async () => {
    const p = await api.get('/api/profile/');
    setProfile(p);
    if (p.is_organizer) {
      try { setStaff(await api.get('/api/organizer/teachers')); }
      catch (e) { setError(e.message); }
    }
  };
  useEffect(() => { load().catch((e) => setError(e.message)); }, []);

  const join = async (e) => {
    e.preventDefault();
    setMsg(''); setError('');
    try {
      const r = await api.post(`/api/organizer/join?code=${encodeURIComponent(code)}`);
      setMsg(`Вы присоединились к организации: ${r.organizer}`);
      load();
    } catch (e2) { setError(e2.message); }
  };

  const genCode = async (regenerate) => {
    const r = await api.post(`/api/organizer/invite-code?regenerate=${regenerate}`);
    setStaff((s) => ({ ...(s || { teachers: [], totals: {} }), invite_code: r.invite_code }));
  };

  const detach = async (id) => {
    await api.delete(`/api/organizer/teachers/${id}`);
    load();
  };

  const leave = async () => {
    await api.post('/api/organizer/leave');
    setMsg('Вы вышли из организации');
    load();
  };

  if (!profile) return <p className="muted">Загрузка…</p>;

  return (
    <div>
      <h1>🏫 Команда</h1>
      {error && <div className="alert alert-error">{error}</div>}
      {msg && <div className="alert alert-ok">{msg}</div>}

      {profile.is_organizer ? (
        <>
          <div className="card">
            <h2>Приглашение преподавателей</h2>
            <p className="muted">Преподаватель вводит этот код у себя на странице «Команда»
              и попадает в ваш штат. Вы увидите статистику по его ученикам, занятиям и выручке.</p>
            {staff?.invite_code
              ? <p>Код-приглашение: <b style={{ fontSize: '1.2em', letterSpacing: 2 }}>{staff.invite_code}</b></p>
              : <button className="btn" onClick={() => genCode(false)}>Создать код</button>}
            {staff?.invite_code && (
              <button className="btn btn-ghost" onClick={() => genCode(true)}>Перевыпустить код</button>
            )}
          </div>

          {staff && staff.teachers.length > 0 && (
            <div className="stat-grid">
              <div className="card stat-card"><div className="stat-icon">👥</div>
                <div><div className="stat-value">{staff.totals.students}</div>
                  <div className="muted">учеников в штате</div></div></div>
              <div className="card stat-card"><div className="stat-icon">✅</div>
                <div><div className="stat-value">{staff.totals.lessons_conducted}</div>
                  <div className="muted">проведено · {fmtHours(staff.totals.minutes_conducted)}</div></div></div>
              <div className="card stat-card"><div className="stat-icon">💰</div>
                <div><div className="stat-value">{staff.totals.earned} ₽</div>
                  <div className="muted">начислено штатом</div></div></div>
              <div className="card stat-card"><div className="stat-icon">⚠️</div>
                <div><div className="stat-value">{staff.totals.debt} ₽</div>
                  <div className="muted">к оплате</div></div></div>
            </div>
          )}

          <h2>Преподаватели штата</h2>
          {staff && staff.teachers.length === 0 && (
            <p className="muted">Пока никто не присоединился. Отправьте преподавателям код-приглашение.</p>
          )}
          {staff && staff.teachers.map((t) => (
            <TeacherCard key={t.teacher_id} t={t} onDetach={detach} />
          ))}
        </>
      ) : (
        <div className="card">
          <h2>Моя организация</h2>
          {profile.organizer_id ? (
            <>
              <p>Вы состоите в штате организации. Руководитель видит вашу статистику.</p>
              <button className="btn btn-ghost" onClick={leave}>Выйти из организации</button>
            </>
          ) : (
            <form onSubmit={join}>
              <p className="muted">Если вы работаете в команде репетиторов, введите код-приглашение
                руководителя — он получит статистику по вашим занятиям.</p>
              <input value={code} onChange={(e) => setCode(e.target.value)}
                     placeholder="ORG-XXXXXXXX" required style={{ maxWidth: 240 }} />
              <button className="btn" type="submit" style={{ marginLeft: 8 }}>Присоединиться</button>
            </form>
          )}
        </div>
      )}
    </div>
  );
}
