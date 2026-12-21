import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { fmtDateTime } from '../utils.js';

// Публичная страница переноса занятий — доступна ученику по ссылке, без входа.
export default function PublicReschedule() {
  const { token } = useParams();
  const [info, setInfo] = useState(null);
  const [lessons, setLessons] = useState([]);
  const [lessonId, setLessonId] = useState('');
  const [slots, setSlots] = useState([]);
  const [newTime, setNewTime] = useState('');
  const [error, setError] = useState('');
  const [submitError, setSubmitError] = useState('');
  const [done, setDone] = useState(false);

  useEffect(() => {
    fetch(`/api/public/students/${token}`)
      .then(async (r) => {
        if (!r.ok) throw new Error((await r.json()).detail || 'Ошибка');
        return r.json();
      })
      .then(setInfo)
      .catch((e) => setError(e.message));
    fetch(`/api/public/students/${token}/lessons`)
      .then((r) => (r.ok ? r.json() : []))
      .then((l) => { setLessons(l); if (l.length) setLessonId(l[0].id); })
      .catch(() => {});
  }, [token]);

  const loadSlots = async () => {
    if (!lessonId) return;
    const r = await fetch(`/api/public/students/${token}/slots?lesson_id=${lessonId}`);
    if (r.ok) {
      const data = await r.json();
      setSlots(data);
      setNewTime(data[0] || '');
    } else {
      setSlots([]);
    }
  };

  useEffect(() => { loadSlots(); /* eslint-disable-line */ }, [lessonId]);

  const submit = async (e) => {
    e.preventDefault();
    try {
      const r = await fetch('/api/public/reschedule', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token, lesson_id: lessonId, new_time: newTime }),
      });
      if (!r.ok) throw new Error((await r.json()).detail || 'Ошибка');
      setDone(true);
    } catch (err) {
      setSubmitError(err.message);
    }
  };

  if (error) {
    return (
      <div className="auth-page">
        <div className="auth-card">
          <h1>😕</h1>
          <p>{error}</p>
        </div>
      </div>
    );
  }

  if (done) {
    return (
      <div className="auth-page">
        <div className="auth-card">
          <h1>✅ Готово</h1>
          <p>Занятие перенесено на <b>{fmtDateTime(newTime)}</b>.</p>
          <p className="muted">Преподаватель получил уведомление.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={submit}>
        <h1>Перенос занятия</h1>
        {info && (
          <p className="muted">
            {info.first_name} {info.last_name || ''} · {info.subject} · преподаватель: {info.teacher_name}
          </p>
        )}
        {lessons.length === 0 ? (
          <p className="muted">Нет предстоящих занятий для переноса.</p>
        ) : (
          <>
            {submitError && <div className="alert alert-error">{submitError}</div>}
            <label>Занятие
              <select value={lessonId} onChange={(e) => setLessonId(e.target.value)}>
                {lessons.map((l) => (
                  <option key={l.id} value={l.id}>{fmtDateTime(l.scheduled_time)}</option>
                ))}
              </select>
            </label>
            <label>Новое время (свободные слоты)
              <select value={newTime} onChange={(e) => setNewTime(e.target.value)}>
                {slots.map((s) => <option key={s} value={s}>{fmtDateTime(s)}</option>)}
              </select>
            </label>
            {slots.length === 0 && <p className="muted">Свободных слотов не найдено — уточните время у преподавателя.</p>}
            <button className="btn btn-primary btn-block" type="submit" disabled={!newTime}>
              Перенести
            </button>
          </>
        )}
      </form>
    </div>
  );
}
