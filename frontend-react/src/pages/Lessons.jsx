import { useState, useEffect, useCallback } from 'react';
import { api } from '../api.js';
import LessonRow from '../components/LessonRow.jsx';

export default function Lessons() {
  const [lessons, setLessons] = useState([]);
  const [students, setStudents] = useState([]);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [selected, setSelected] = useState([]);
  const [form, setForm] = useState({
    student_id: '', scheduled_time: '', duration_minutes: 60, repeat: 1,
  });

  const load = useCallback(async () => {
    try {
      const today = new Date().toISOString().split('T')[0];
      const lessons = await api.get(`/api/lessons/?start=${today}`);
      const sts = await api.get('/api/students/');
      setStudents(sts);
      setLessons(lessons);
      setError('');
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const act = async (id, action) => {
    try {
      await api.patch(`/api/lessons/${id}/status`, { action });
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const create = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        student_id: form.student_id,
        scheduled_time: form.scheduled_time,
        duration_minutes: Number(form.duration_minutes),
      };
      if (Number(form.repeat) > 1) {
        payload.recurrence_rule = `FREQ=WEEKLY;COUNT=${Number(form.repeat)}`;
      }
      await api.post('/api/lessons/', payload);
      setShowForm(false);
      setForm({ student_id: '', scheduled_time: '', duration_minutes: 60, repeat: 1 });
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const bulkConduct = async () => {
    if (!selected.length) return;
    try {
      await api.patch('/api/lessons/bulk', { lesson_ids: selected, action: 'conducted' });
      setSelected([]);
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const nameOf = (id) => {
    const s = students.find((x) => x.id === id);
    return s ? `${s.first_name} ${s.last_name || ''}`.trim() : '';
  };

  const actions = (l) => {
    if (l.status !== 'scheduled' && !(l.status === 'conducted' && !l.paid)) return null;
    return (
      <>
        {l.status === 'scheduled' && (
          <>
            <button className="btn btn-sm btn-primary" onClick={() => act(l.id, 'conducted')}>Проведено</button>
            <button className="btn btn-sm" onClick={() => act(l.id, 'miss_teacher')}>Пропуск</button>
            <button className="btn btn-sm" onClick={() => act(l.id, 'cancel_teacher')}>Отменить</button>
          </>
        )}
        {l.status === 'conducted' && !l.paid && (
          <>
            <button className="btn btn-sm btn-pay" onClick={() => markPaid(l)}>Оплачено</button>
            <button className="btn btn-sm" onClick={() => requestPayment(l)}>💳 Ссылка на оплату</button>
          </>
        )}
      </>
    );
  };

  const markPaid = async (l) => {
    try {
      await api.patch(`/api/lessons/${l.id}`, { paid: true });
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const requestPayment = async (l) => {
    try {
      const p = await api.post(`/api/payments/?student_id=${l.student_id}&lesson_id=${l.id}`);
      await navigator.clipboard.writeText(p.url).catch(() => {});
      window.prompt(`Ссылка на оплату ${p.amount} ₽ (скопирована в буфер обмена) — отправьте родителю:`, p.url);
    } catch (e) {
      setError(e.message);
    }
  };

  const toggleSelect = (id) =>
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));

  const exportJournal = async () => {
    try {
      const res = await fetch('/api/lessons/export.xlsx', {
        headers: { Authorization: `Bearer ${localStorage.getItem('tutor_token') || ''}` },
        credentials: 'include',
      });
      if (!res.ok) throw new Error('Не удалось скачать журнал');
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `journal_${new Date().toISOString().split('T')[0]}.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <div>
      <div className="page-head">
        <h1>Занятия</h1>
        <div>
          <button className="btn" onClick={exportJournal}>📥 Журнал в Excel</button>
          {selected.length > 0 && (
            <button className="btn" onClick={bulkConduct}>Отметить проведёнными ({selected.length})</button>
          )}
          <button className="btn btn-primary" onClick={() => setShowForm(!showForm)}>
            {showForm ? 'Скрыть' : '+ Занятие'}
          </button>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {showForm && (
        <form className="card form-grid" onSubmit={create}>
          <label>Ученик
            <select value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })} required>
              <option value="">— выберите —</option>
              {students.map((s) => <option key={s.id} value={s.id}>{nameOf(s.id)}</option>)}
            </select>
          </label>
          <label>Дата и время
            <input type="datetime-local" value={form.scheduled_time}
                   onChange={(e) => setForm({ ...form, scheduled_time: e.target.value })} required />
          </label>
          <label>Длительность (мин)
            <input type="number" min={15} step={15} value={form.duration_minutes}
                   onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} />
          </label>
          <label>Повторять еженедельно (раз)
            <input type="number" min={1} max={52} value={form.repeat}
                   onChange={(e) => setForm({ ...form, repeat: e.target.value })} />
          </label>
          <button className="btn btn-primary" type="submit">Создать</button>
        </form>
      )}

      {lessons.length === 0 && !error && <p className="muted">Предстоящих занятий нет.</p>}
      {lessons.map((l) => (
        <LessonRow key={l.id} lesson={l} studentName={nameOf(l.student_id)}
                   selected={selected.includes(l.id)} onSelect={toggleSelect}
                   actions={actions(l)} />
      ))}
    </div>
  );
}
