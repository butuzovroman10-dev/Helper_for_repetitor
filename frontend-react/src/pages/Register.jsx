import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api.js';

export default function Register() {
  const [form, setForm] = useState({
    email: '', password: '', first_name: '', last_name: '', consent: false,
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
        <input type="password" placeholder="Пароль (минимум 8 символов)" minLength={8}
               value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
        <label style={{ display: 'flex', gap: 8, alignItems: 'flex-start', fontSize: 14, textAlign: 'left' }}>
          <input type="checkbox" style={{ width: 'auto', marginTop: 3 }} required
                 checked={form.consent}
                 onChange={(e) => setForm({ ...form, consent: e.target.checked })} />
          <span>Согласен на обработку персональных данных и принимаю{' '}
            <Link to="/privacy">политику конфиденциальности</Link> (152-ФЗ)</span>
        </label>
        <button className="btn btn-primary btn-block" type="submit">Создать аккаунт</button>
        <p className="muted">Уже есть аккаунт? <Link to="/login">Войти</Link></p>
      </form>
    </div>
  );
}
