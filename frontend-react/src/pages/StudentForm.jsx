import { useState, useEffect } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { api } from '../api.js';

export default function StudentForm() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const [searchParams] = useSearchParams();
  const [form, setForm] = useState({
    first_name: '', last_name: '', subject: '', grade: '', price: '', parent_name: '', parent_tg: '', phone: '', tg_account: '', notes: '',
  });
  const [error, setError] = useState('');
  const [hint, setHint] = useState('');
  const [consent, setConsent] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (isEdit) {
      api.get(`/api/students/${id}`).then((s) => setForm({
        first_name: s.first_name, last_name: s.last_name || '', subject: s.subject || '', grade: s.grade || '', price: s.price || '',
        parent_name: s.parent_name || '', parent_tg: s.parent_tg || '', phone: s.phone || '', tg_account: s.tg_account || '',
        notes: s.notes || '',
      })).catch((e) => setError(e.message));
    } else {
      // Дублирование карточки: ?from=<id> — копируем всё, кроме предмета
      const fromId = searchParams.get('from');
      if (fromId) {
        api.get(`/api/students/${fromId}`).then((s) => {
          setForm({
            first_name: s.first_name, last_name: s.last_name || '', subject: '', grade: s.grade || '', price: s.price || '',
            parent_name: s.parent_name || '', parent_tg: s.parent_tg || '', phone: s.phone || '',
            tg_account: s.tg_account || '', notes: s.notes || '',
          });
          setHint(`Карточка скопирована от ${s.first_name}. Укажите предмет — остальные данные (родитель, контакты) перенесены.`);
        }).catch((e) => setError(e.message));
      }
    }
  }, [id, isEdit, searchParams]);

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    const subject = form.subject.trim();
    if (!subject) return setError('Укажите предмет');
    if (/[,;]/.test(subject)) {
      return setError('Один предмет на карточку. Для другого предмета создайте отдельную карточку ученика.');
    }
    try {
      const payload = { ...form, subject, grade: form.grade === '' ? null : Number(form.grade), price: form.price === '' ? null : Number(form.price) };
      if (isEdit) {
        await api.put(`/api/students/${id}`, payload);
        navigate(`/students/${id}`);
      } else {
        const created = await api.post('/api/students/', payload);
        navigate(`/students/${created.id}`);
      }
    } catch (err) {
      setError(err.message);
    }
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <div>
      <h1>{isEdit ? 'Редактировать ученика' : 'Новый ученик'}</h1>
      {error && <div className="alert alert-error">{error}</div>}
      {hint && <div className="alert alert-success">{hint}</div>}
      <p className="muted">Одна карточка — один предмет. Если ученик занимается по нескольким предметам
        (например, 1 раз в неделю по физике и 2 раза по математике), создайте для каждого предмета свою карточку —
        тогда у каждой будет своё расписание и своя частота занятий.</p>
      <form className="card form-grid" onSubmit={submit}>
        <label>Имя *<input value={form.first_name} onChange={set('first_name')} required /></label>
        <label>Фамилия<input value={form.last_name} onChange={set('last_name')} /></label>
        <label>Предмет *<input placeholder="например: физика" value={form.subject} onChange={set('subject')} required /></label>
        <label>Класс<input type="number" min={1} max={11} placeholder="9 → ОГЭ, 10–11 → ЕГЭ" value={form.grade} onChange={set('grade')} /></label>
        <label>Стоимость занятия, ₽<input type="number" min={0} step={50} placeholder="например: 1500" value={form.price} onChange={set('price')} /></label>
        <label>Имя родителя<input value={form.parent_name} onChange={set('parent_name')} /></label>
        <label>Telegram родителя<input placeholder="@username" value={form.parent_tg} onChange={set('parent_tg')} /></label>
        <label>Телефон<input value={form.phone} onChange={set('phone')} /></label>
        <label>Telegram ученика<input value={form.tg_account} onChange={set('tg_account')} /></label>
        <label className="span-2">Заметки<textarea rows={3} value={form.notes} onChange={set('notes')} /></label>
        <label className="span-2" style={{ display: 'flex', gap: 8, alignItems: 'flex-start', fontSize: 14 }}>
          <input type="checkbox" style={{ width: 'auto', marginTop: 3 }} required
                 checked={consent} onChange={(e) => setConsent(e.target.checked)} />
          <span>Родитель (законный представитель) ученика уведомлён и дал согласие на обработку
            персональных данных ученика и своих данных (имя, телефон, Telegram) — 152-ФЗ, ст. 9.
            Для несовершеннолетнего согласие даёт законный представитель.</span>
        </label>
        <div className="span-2">
          <button className="btn btn-primary" type="submit">Сохранить</button>
          <button className="btn" type="button" onClick={() => navigate(-1)}>Отмена</button>
        </div>
      </form>
    </div>
  );
}
