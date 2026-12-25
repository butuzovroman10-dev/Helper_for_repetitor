import { useState, useEffect } from 'react';
import { api } from '../api.js';

export default function Admin() {
  const [profile, setProfile] = useState(null);
  const [overview, setOverview] = useState(null);
  const [users, setUsers] = useState([]);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('');

  const load = async () => {
    const p = await api.get('/api/profile/');
    setProfile(p);
    if (p.is_admin) {
      const [o, u] = await Promise.all([
        api.get('/api/admin/overview'),
        api.get('/api/admin/users'),
      ]);
      setOverview(o);
      setUsers(u);
    }
  };
  useEffect(() => { load().catch((e) => setError(e.message)); }, []);

  const patch = async (id, params) => {
    try {
      await api.patch(`/api/admin/users/${id}?${params}`);
      load();
    } catch (e) { setError(e.message); }
  };

  const remove = async (id, email) => {
    if (!window.confirm(`Удалить ${email} и ВСЕ его данные? Действие необратимо.`)) return;
    try { await api.delete(`/api/admin/users/${id}`); load(); }
    catch (e) { setError(e.message); }
  };

  if (!profile) return <p className="muted">Загрузка…</p>;
  if (!profile.is_admin) return <div className="alert alert-error">Доступ только для администратора.</div>;

  const shown = users.filter((u) =>
    !filter || `${u.name} ${u.email}`.toLowerCase().includes(filter.toLowerCase()));

  return (
    <div>
      <h1>🛠️ Админ-панель</h1>
      {error && <div className="alert alert-error">{error}</div>}

      {overview && (
        <div className="stat-grid">
          <div className="card stat-card"><div className="stat-icon">👤</div>
            <div><div className="stat-value">{overview.users_total}</div>
              <div className="muted">пользователей · организаторов {overview.organizers}</div></div></div>
          <div className="card stat-card"><div className="stat-icon">👥</div>
            <div><div className="stat-value">{overview.students_total}</div>
              <div className="muted">учеников на платформе</div></div></div>
          <div className="card stat-card"><div className="stat-icon">📚</div>
            <div><div className="stat-value">{overview.lessons_total}</div>
              <div className="muted">занятий · проведено {overview.lessons_conducted}</div></div></div>
          <div className="card stat-card"><div className="stat-icon">✈️</div>
            <div><div className="stat-value">{overview.telegram_connected}</div>
              <div className="muted">привязано Telegram · заблокировано {overview.users_blocked}</div></div></div>
        </div>
      )}

      <div className="card">
        <h2>Пользователи</h2>
        <input placeholder="Поиск по имени или email" value={filter}
               onChange={(e) => setFilter(e.target.value)} style={{ maxWidth: 320, marginBottom: 12 }} />
        <table className="table">
          <thead>
            <tr><th>Пользователь</th><th>Роль</th><th>Ученики</th><th>Занятия</th><th>TG</th><th>Действия</th></tr>
          </thead>
          <tbody>
            {shown.map((u) => (
              <tr key={u.id} style={u.is_blocked ? { opacity: 0.45 } : undefined}>
                <td><b>{u.name}</b><br /><span className="muted">{u.email}</span>
                  {u.organizer && <><br /><span className="muted">штат: {u.organizer}</span></>}</td>
                <td>{u.is_admin ? '👑 админ ' : ''}{u.is_organizer ? '🏫 организатор' : 'репетитор'}</td>
                <td>{u.students}</td>
                <td>{u.lessons}</td>
                <td>{u.telegram_connected ? '✅' : '—'}</td>
                <td>
                  <button className="btn btn-ghost"
                          onClick={() => patch(u.id, `is_blocked=${!u.is_blocked}`)}>
                    {u.is_blocked ? 'Разблокировать' : 'Блокировать'}
                  </button>
                  <button className="btn btn-ghost"
                          onClick={() => patch(u.id, `is_organizer=${!u.is_organizer}`)}>
                    {u.is_organizer ? 'Снять организатора' : 'В организаторы'}
                  </button>
                  {u.id !== profile.id && (
                    <button className="btn btn-ghost" onClick={() => remove(u.id, u.email)}>🗑</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
