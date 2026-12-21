import { useState, useEffect, useCallback } from 'react';
import { api } from '../api.js';

export default function TopicsChecklist({ studentId, grade, subject }) {
  const [topics, setTopics] = useState(null);
  const [newTopic, setNewTopic] = useState('');
  const [error, setError] = useState('');

  const load = useCallback(() => {
    api.get(`/api/students/${studentId}/topics`)
      .then(setTopics)
      .catch((e) => setError(e.message));
  }, [studentId]);

  useEffect(() => { load(); }, [load]);

  const toggle = async (t) => {
    try {
      await api.patch(`/api/students/${studentId}/topics/${t.id}`, { done: !t.done });
      load();
    } catch (e) { setError(e.message); }
  };

  const add = async (e) => {
    e.preventDefault();
    if (!newTopic.trim()) return;
    try {
      await api.post(`/api/students/${studentId}/topics`, { name: newTopic.trim() });
      setNewTopic('');
      load();
    } catch (err) { setError(err.message); }
  };

  const remove = async (t) => {
    try {
      await api.delete(`/api/students/${studentId}/topics/${t.id}`);
      load();
    } catch (e) { setError(e.message); }
  };

  const reseed = async () => {
    if (!window.confirm('Пересоздать чек-лист по кодификатору? Текущие отметки прогресса сбросятся.')) return;
    try {
      await api.post(`/api/students/${studentId}/topics/seed`);
      load();
    } catch (e) { setError(e.message); }
  };

  if (topics === null) return <p className="muted">Загрузка тем…</p>;

  const done = topics.filter((t) => t.done).length;
  const pct = topics.length ? Math.round((100 * done) / topics.length) : 0;
  const exam = topics.length ? (topics[0].source === 'oge' ? 'ОГЭ' : topics[0].source === 'ege' ? 'ЕГЭ' : '') : '';

  return (
    <div>
      {error && <div className="alert alert-error">{error}</div>}
      {topics.length > 0 && (
        <div className="topics-progress">
          <div className="progress-bar"><div className="progress-fill" style={{ width: `${pct}%` }} /></div>
          <span className="muted">{done} из {topics.length} · {pct}%{exam ? ` · ${exam}` : ''}</span>
        </div>
      )}
      {topics.length === 0 && (
        <p className="muted">
          Чек-лист пуст. Укажите класс (9 → ОГЭ, 10–11 → ЕГЭ) и предмет в карточке —
          темы по кодификатору добавятся автоматически, либо добавьте свои ниже.
          {(!grade || !subject) ? ` Сейчас: класс — ${grade || 'не указан'}, предмет — ${subject || 'не указан'}.` : ''}
        </p>
      )}
      <ul className="topic-list">
        {topics.map((t) => (
          <li key={t.id} className={t.done ? 'topic done' : 'topic'}>
            <label>
              <input type="checkbox" checked={t.done} onChange={() => toggle(t)} />
              <span>{t.name}</span>
            </label>
            <button className="btn btn-sm btn-danger topic-del" title="Удалить тему"
                    onClick={() => remove(t)}>✕</button>
          </li>
        ))}
      </ul>
      <form className="inline-form" onSubmit={add}>
        <input placeholder="Своя тема…" value={newTopic} onChange={(e) => setNewTopic(e.target.value)} />
        <button className="btn btn-sm" type="submit">Добавить тему</button>
        {topics.length > 0 && <button className="btn btn-sm" type="button" onClick={reseed}>Обновить по кодификатору</button>}
      </form>
    </div>
  );
}
