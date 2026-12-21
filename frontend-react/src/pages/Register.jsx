import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api.js';

export default function Register() {
  const [form, setForm] = useState({
    email: '', password: '', first_name: '', last_name: '',
  });
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    try {
      await api.post('/auth/register', form);
      navigate('/login');
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={submit}>
        <h1>Регистрация</h1>
        {error && <div className="alert alert-error">{error}</div>}
        <input placeholder="Имя" value={form.first_name}
               onChange={(e) => setForm({ ...form, first_name: e.target.value })} required />
        <input placeholder="Фамилия" value={form.last_name}
               onChange={(e) => setForm({ ...form, last_name: e.target.value })} required />
        <input type="email" placeholder="Email" value={form.email}
               onChange={(e) => setForm({ ...form, email: e.target.value })} required />
        <input type="password" placeholder="Пароль (минимум 6 символов)" minLength={6}
               value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
        <button className="btn btn-primary btn-block" type="submit">Создать аккаунт</button>
        <p className="muted">Уже есть аккаунт? <Link to="/login">Войти</Link></p>
      </form>
    </div>
  );
}
