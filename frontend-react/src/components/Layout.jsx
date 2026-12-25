import { useState, useEffect } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { logout as apiLogout, api } from '../api.js';

export default function Layout() {
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    api.get('/api/profile/').then(setProfile).catch(() => {});
  }, []);

  const toggleTheme = () => {
    const next = document.documentElement.dataset.theme === 'dark' ? '' : 'dark';
    document.documentElement.dataset.theme = next;
    localStorage.setItem('theme', next);
  };

  const logout = async () => {
    await apiLogout(); // снимает httpOnly-cookie на сервере и чистит токен
    navigate('/login');
  };

  const nav = [
    { to: '/', label: 'Панель', icon: '📋' },
    { to: '/calendar', label: 'Календарь', icon: '🗓️' },
    { to: '/lessons', label: 'Занятия', icon: '📚' },
    { to: '/students', label: 'Ученики', icon: '👥' },
    { to: '/stats', label: 'Статистика', icon: '📊' },
    { to: '/availability', label: 'Мои окна', icon: '🕒' },
    { to: '/team', label: 'Команда', icon: '🏫' },
    { to: '/settings', label: 'Настройки', icon: '⚙️' },
  ];
  if (profile?.is_admin) nav.push({ to: '/admin', label: 'Админ', icon: '🛠️' });

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="logo">Tutor<span>CRM</span></div>
        <nav>
          {nav.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.to === '/'}>
              <span className="nav-icon">{n.icon}</span> {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <button className="btn btn-ghost" onClick={toggleTheme}>🌓 Тема</button>
          <button className="btn btn-ghost" onClick={logout}>Выйти</button>
        </div>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
