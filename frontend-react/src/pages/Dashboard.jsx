import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import LessonRow from '../components/LessonRow.jsx';
import { fmtDate, dateKey } from '../utils.js';

function rangeISO(offsetStart, offsetEnd) {
  const d = (off) => {
    const t = new Date();
    t.setDate(t.getDate() + off);
    return t.toISOString().split('T')[0];
  };
  return [d(offsetStart), d(offsetEnd)];
}

export default function Dashboard() {
  const [groups, setGroups] = useState([]);
  const [error, setError] = useState('');
  const [students, setStudents] = useState({});

  const load = useCallback(async () => {
    try {
      const [start, end] = rangeISO(-2, 5);
      const lessons = await api.get(`/api/lessons/?start=${start}&end=${end}`);
      const sts = await api.get('/api/students/');
      const map = Object.fromEntries(sts.map((s) => [s.id, `${s.first_name} ${s.last_name || ''}`.trim()]));
      setStudents(map);
      const byDate = {};
      for (const l of lessons) {
        const k = dateKey(l.scheduled_time);
        (byDate[k] = byDate[k] || []).push(l);
      }
      setGroups(Object.entries(byDate).sort(([a], [b]) => a.localeCompare(b)));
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

  const actions = (l) => l.status === 'scheduled' ? (
    <>
      <button className="btn btn-sm btn-primary" onClick={() => act(l.id, 'conducted')}>Проведено</button>
      <button className="btn btn-sm" onClick={() => act(l.id, 'cancel_teacher')}>Отменить</button>
    </>
  ) : l.status === 'conducted' && l.homework_status === 'none' ? (
    <button className="btn btn-sm" onClick={() => act(l.id, 'homework')}>Задать ДЗ</button>
  ) : l.status === 'conducted' && l.homework_status === 'assigned' ? (
    <button className="btn btn-sm" onClick={() => act(l.id, 'completed')}>ДЗ сдано</button>
  ) : null;

  return (
    <div>
      <div className="page-head">
        <h1>Панель</h1>
        <Link className="btn btn-primary" to="/lessons">+ Занятие</Link>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {groups.length === 0 && !error && (
        <div className="card">
          <p className="muted">Занятий в ближайшие дни нет.</p>
          <p>
            <Link to="/availability">Укажите свои окна доступности</Link>, затем добавьте ученика
            и нажмите «Составить расписание» в его карточке — система подберёт время автоматически.
          </p>
        </div>
      )}
      {groups.map(([date, lessons]) => {
        const todayKey = dateKey(new Date().toISOString());
        return (
          <section key={date} className="day-group">
            <h2 className={date === todayKey ? 'today' : ''}>{fmtDate(lessons[0].scheduled_time)}</h2>
            {lessons.map((l) => (
              <LessonRow key={l.id} lesson={l} studentName={students[l.student_id]} actions={actions(l)} />
            ))}
          </section>
        );
      })}
    </div>
  );
}
