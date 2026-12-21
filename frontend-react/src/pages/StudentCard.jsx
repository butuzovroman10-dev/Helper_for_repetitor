import { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api.js';
import AvailabilityEditor from '../components/AvailabilityEditor.jsx';
import LessonRow from '../components/LessonRow.jsx';
import TopicsChecklist from '../components/TopicsChecklist.jsx';

export default function StudentCard() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [student, setStudent] = useState(null);
  const [lessons, setLessons] = useState([]);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [link, setLink] = useState('');
  const [gen, setGen] = useState({ weeks: 4, lessons_per_week: 1, duration_minutes: 60 });

  const load = useCallback(async () => {
    try {
      const s = await api.get(`/api/students/${id}`);
      const today = new Date().toISOString().split('T')[0];
      const l = await api.get(`/api/lessons/?start=2020-01-01&end=2100-01-01`);
      setStudent(s);
      setLessons(l.filter((x) => x.student_id === id).sort((a, b) => a.scheduled_time.localeCompare(b.scheduled_time)));
      setError('');
    } catch (e) {
      setError(e.message);
    }
  }, [id]);

  useEffect(() => { load(); }, [load]);

  const generate = async () => {
    try {
      const created = await api.post('/api/schedule/generate', {
        student_id: id,
        weeks: Number(gen.weeks),
        lessons_per_week: Number(gen.lessons_per_week),
        duration_minutes: Number(gen.duration_minutes),
      });
      setNotice(`Составлено занятий: ${created.length}. Первое: ` +
        new Date(created[0].scheduled_time).toLocaleString('ru-RU'));
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const makeLink = async () => {
    try {
      const res = await api.post(`/api/students/${id}/reschedule-link`);
      setLink(window.location.origin + res.path);
    } catch (e) {
      setError(e.message);
    }
  };

  const remove = async () => {
    if (!window.confirm('Удалить ученика и всю историю занятий?')) return;
    try {
      await api.delete(`/api/students/${id}`);
      navigate('/students');
    } catch (e) {
      setError(e.message);
    }
  };

  if (!student) return <div>{error || 'Загрузка…'}</div>;
  const name = `${student.first_name} ${student.last_name || ''}`.trim();

  return (
    <div>
      <div className="page-head">
        <h1>{name}</h1>
        <div>
          <Link className="btn" to={`/students/${id}/edit`}>Редактировать</Link>
          <Link className="btn" to={`/students/new?from=${id}`}>Копия для другого предмета</Link>
          <button className="btn btn-danger" onClick={remove}>Удалить</button>
        </div>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      <div className="card">
        <p><b>Предмет:</b> {student.subject || '—'}{student.grade ? ` · ${student.grade} класс` : ''}</p>
        <p><b>Родитель:</b> {student.parent_name || '—'} · <b>Телефон:</b> {student.phone || '—'}</p>
        <p><b>Telegram родителя:</b> {student.parent_tg || '—'}</p>
        <p><b>Telegram:</b> {student.tg_account || '—'}</p>
        {student.notes && <p><b>Заметки:</b> {student.notes}</p>}
      </div>

      <div className="card">
        <h2>📊 Статистика</h2>
        {(() => {
          const done = lessons.filter((l) => l.status === 'conducted');
          const upcoming = lessons.filter((l) => l.status === 'scheduled');
          const cancelled = lessons.filter((l) => l.status && l.status.startsWith('cancelled'));
          const mins = done.reduce((a, l) => a + (l.duration_minutes || 60), 0);
          const price = student.price;
          const earned = price != null ? price * done.length : null;
          const debt = price != null ? price * done.filter((l) => !l.paid).length : null;
          return (
            <div>
              <p>
                Всего занятий: <b>{lessons.length}</b> · проведено: <b>{done.length}</b> ({Math.floor(mins / 60)} ч {String(mins % 60).padStart(2, '0')} мин)
                {' '}· предстоит: <b>{upcoming.length}</b> · отменено: <b>{cancelled.length}</b>
              </p>
              {price != null && (
                <p>
                  💰 Ставка: <b>{price} ₽</b>/занятие · начислено: <b>{earned} ₽</b>
                  {debt > 0 ? <> · <span className="chip chip-warn">⚠️ долг {debt} ₽</span></> : ' · всё оплачено ✅'}
                </p>
              )}
            </div>
          );
        })()}
        <p className="muted">Сводная статистика по всем ученикам и предметам — в Telegram-боте (кнопка «📊 Статистика»).</p>
      </div>

      <div className="card">
        <h2>📚 Темы {student.grade === 9 ? 'ОГЭ' : (student.grade >= 10 ? 'ЕГЭ' : '')}</h2>
        <p className="muted">Чек-лист по кодификатору: отмечайте пройденное. Прогресс виден здесь и в Telegram-боте.</p>
        <TopicsChecklist studentId={id} grade={student.grade} subject={student.subject} />
      </div>

      <div className="card">
        <h2>Окна доступности ученика</h2>
        <p className="muted">Время, в которое ученик может заниматься. Расписание составляется на пересечении с вашими окнами.</p>
        <AvailabilityEditor
          fetchUrl={`/api/availability/students/${id}`}
          makeAddUrl={() => `/api/availability/students/${id}`}
          makeDeleteUrl={(wId) => `/api/availability/students/${id}/${wId}`}
          emptyHint="Окна не заданы — ученик не сможет заниматься (и переносить занятия)."
        />
      </div>

      <div className="card">
        <h2>Автоматическое расписание</h2>
        <div className="inline-form">
          <label>Недель <input type="number" min={1} max={12} value={gen.weeks}
                 onChange={(e) => setGen({ ...gen, weeks: e.target.value })} /></label>
          <label>Занятий в неделю <input type="number" min={1} max={7} value={gen.lessons_per_week}
                 onChange={(e) => setGen({ ...gen, lessons_per_week: e.target.value })} /></label>
          <label>Минут <input type="number" min={15} step={15} value={gen.duration_minutes}
                 onChange={(e) => setGen({ ...gen, duration_minutes: e.target.value })} /></label>
          <button className="btn btn-primary" onClick={generate}>Составить расписание</button>
        </div>
      </div>

      <div className="card">
        <h2>Ссылка для переноса занятий</h2>
        <p className="muted">Отправьте её ученику (или родителю): по ней можно переносить предстоящие занятия без входа. При переносе вам придёт уведомление в Telegram.</p>
        <div className="inline-form">
          <button className="btn" onClick={makeLink}>Сгенерировать ссылку</button>
          {link && (
            <>
              <code className="link-code">{link}</code>
              <button className="btn btn-sm" onClick={() => navigator.clipboard.writeText(link)}>Копировать</button>
            </>
          )}
        </div>
      </div>

      <h2>Все занятия</h2>
      {lessons.length === 0 && <p className="muted">Занятий пока нет.</p>}
      {lessons.map((l) => (
        <LessonRow key={l.id} lesson={l} studentName={name} />
      ))}
    </div>
  );
}
