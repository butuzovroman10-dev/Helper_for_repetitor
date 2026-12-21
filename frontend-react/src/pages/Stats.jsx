import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';

const fmtHours = (mins) => `${Math.floor(mins / 60)} ч ${String(mins % 60).padStart(2, '0')} мин`;

function ProgressBar({ done, total }) {
  const pct = total ? Math.round((100 * done) / total) : 0;
  return (
    <div className="stat-progress">
      <div className="progress-bar">
        <div className="progress-fill" style={{ width: `${pct}%` }} />
      </div>
      <span className="muted">{done}/{total} · {pct}%</span>
    </div>
  );
}

function StatCard({ icon, label, value, sub }) {
  return (
    <div className="card stat-card">
      <div className="stat-icon">{icon}</div>
      <div>
        <div className="stat-value">{value}</div>
        <div className="muted">{label}</div>
        {sub && <div className="muted stat-sub">{sub}</div>}
      </div>
    </div>
  );
}

export default function Stats() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.get('/api/stats/').then(setData).catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!data) return <p className="muted">Загрузка…</p>;

  const t = (k) => data.per_student.reduce((a, r) => a + r[k], 0);
  const avgTopics = (() => {
    const withTopics = data.per_student.filter((r) => r.topics_total > 0);
    if (!withTopics.length) return '—';
    const pct = withTopics.reduce((a, r) => a + r.topics_done / r.topics_total, 0) / withTopics.length;
    return `${Math.round(100 * pct)}%`;
  })();

  return (
    <div>
      <h1>📊 Статистика</h1>

      <div className="stat-grid">
        <StatCard icon="📚" label="Всего занятий" value={t('lessons_total')} />
        <StatCard icon="✅" label="Проведено" value={t('lessons_conducted')}
                  sub={fmtHours(t('minutes_conducted'))} />
        <StatCard icon="⏳" label="Предстоит" value={t('lessons_upcoming')} />
        <StatCard icon="🎯" label="Средний прогресс тем" value={avgTopics} />
        <StatCard icon="💰" label="Начислено" value={`${t('earned')} ₽`} />
        <StatCard icon="⚠️" label="К оплате" value={`${t('debt')} ₽`}
                  sub={t('debt') > 0 ? 'есть неоплаченные занятия' : 'всё оплачено'} />
      </div>

      <div className="card">
        <h2>По предметам</h2>
        {data.per_subject.length === 0 && <p className="muted">Учеников пока нет.</p>}
        {data.per_subject.map((s) => (
          <div key={s.subject} className="stat-row">
            <div className="stat-row-head">
              <b>📘 {s.subject || '—'}</b>
              <span className="muted">{s.students} {s.students === 1 ? 'ученик' : 'ученика'}</span>
            </div>
            <div className="stat-chips">
              <span className="chip">✅ {s.lessons_conducted} проведено</span>
              <span className="chip">⏳ {s.lessons_upcoming} предстоит</span>
              <span className="chip">🕒 {fmtHours(s.minutes_conducted)}</span>
              {s.earned > 0 && <span className="chip">💰 {s.earned} ₽</span>}
            </div>
            {s.topics_total > 0 && <ProgressBar done={s.topics_done} total={s.topics_total} />}
          </div>
        ))}
      </div>

      <div className="card">
        <h2>По ученикам</h2>
        {data.per_student.length === 0 && <p className="muted">Учеников пока нет.</p>}
        {data.per_student.map((s) => (
          <div key={s.student_id} className="stat-row">
            <div className="stat-row-head">
              <Link to={`/students/${s.student_id}`}><b>{s.name}</b></Link>
              <span className="muted">{s.subject || '—'}{s.grade ? ` · ${s.grade} класс` : ''}</span>
            </div>
            <div className="stat-chips">
              <span className="chip">всего {s.lessons_total}</span>
              <span className="chip">✅ {s.lessons_conducted}</span>
              <span className="chip">⏳ {s.lessons_upcoming}</span>
              <span className="chip">❌ {s.lessons_cancelled}</span>
              <span className="chip">🕒 {fmtHours(s.minutes_conducted)}</span>
              {s.price != null && s.price > 0 && <span className="chip">ставка {s.price} ₽</span>}
              {s.earned > 0 && <span className="chip">💰 {s.earned} ₽</span>}
              {s.debt > 0 && <span className="chip chip-warn">⚠️ долг {s.debt} ₽</span>}
            </div>
            {s.topics_total > 0 && <ProgressBar done={s.topics_done} total={s.topics_total} />}
          </div>
        ))}
      </div>
    </div>
  );
}
