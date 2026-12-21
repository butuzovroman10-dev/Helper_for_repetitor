import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, setToken } from '../api.js';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    try {
      const res = await api.post('/auth/login', { email, password });
      setToken(res.access_token);
      navigate('/');
    } catch (err) {
      setError(err.message);
    }
  };

  const loginGoogle = async () => {
    try {
      const res = await api.get('/auth/google/url');
      window.location.href = res.url;
    } catch (err) {
      setError('Не удалось начать вход через Google: ' + err.message);
    }
  };

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={submit}>
        <h1>Tutor<span>CRM</span></h1>
        <p className="muted">Вход для преподавателя</p>
        {error && <div className="alert alert-error">{error}</div>}
        <input type="email" placeholder="Email" value={email}
               onChange={(e) => setEmail(e.target.value)} required />
        <input type="password" placeholder="Пароль" value={password}
               onChange={(e) => setPassword(e.target.value)} required />
        <button className="btn btn-primary btn-block" type="submit">Войти</button>
        <button className="btn btn-block" type="button" onClick={loginGoogle}>
          🔵 Войти через Google
        </button>
        <p className="muted">
          Нет аккаунта? <Link to="/register">Зарегистрироваться</Link>
        </p>
      </form>
    </div>
  );
}
