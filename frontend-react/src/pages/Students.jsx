import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';

export default function Students() {
  const [students, setStudents] = useState([]);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    try {
      setStudents(await api.get('/api/students/'));
      setError('');
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <div>
      <div className="page-head">
        <h1>Ученики</h1>
        <Link className="btn btn-primary" to="/students/new">+ Ученик</Link>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {students.length === 0 && !error && (
        <div className="card">
          <p className="muted">Пока нет учеников. Добавьте первого — и сможете составлять расписание автоматически.</p>
        </div>
      )}
      <div className="cards-grid">
        {students.map((s) => (
          <Link key={s.id} className="card card-link" to={`/students/${s.id}`}>
            <h3>{s.first_name} {s.last_name}</h3>
            <p className="muted">{s.subject}</p>
            {s.tg_account && <p className="muted">TG: {s.tg_account}</p>}
          </Link>
        ))}
      </div>
    </div>
  );
}
