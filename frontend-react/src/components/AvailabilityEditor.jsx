import { useState, useEffect, useCallback } from 'react';
import { api } from '../api.js';
import { DAYS } from '../utils.js';

/**
 * Редактор окон доступности.
 * fetchUrl — GET список окон; makeAddUrl(data) — POST; makeDeleteUrl(id) — DELETE.
 */
export default function AvailabilityEditor({ fetchUrl, makeAddUrl, makeDeleteUrl, emptyHint }) {
  const [windows, setWindows] = useState([]);
  const [error, setError] = useState('');
  const [day, setDay] = useState(0);
  const [start, setStart] = useState('16:00');
  const [end, setEnd] = useState('19:00');

  const load = useCallback(async () => {
    try {
      setWindows(await api.get(fetchUrl));
      setError('');
    } catch (e) {
      setError(e.message);
    }
  }, [fetchUrl]);

  useEffect(() => { load(); }, [load]);

  const add = async (e) => {
    e.preventDefault();
    try {
      await api.post(makeAddUrl(), { day_of_week: Number(day), start_time: start, end_time: end });
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const remove = async (id) => {
    try {
      await api.delete(makeDeleteUrl(id));
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const sorted = [...windows].sort((a, b) => a.day_of_week - b.day_of_week || a.start_time.localeCompare(b.start_time));

  return (
    <div className="avail-editor">
      {error && <div className="alert alert-error">{error}</div>}
      {sorted.length === 0 && !error && <p className="muted">{emptyHint}</p>}
      <ul className="avail-list">
        {sorted.map((w) => (
          <li key={w.id}>
            <span className="avail-day">{DAYS[w.day_of_week]}</span>
            <span className="avail-time">{w.start_time.slice(0, 5)} — {w.end_time.slice(0, 5)}</span>
            <button className="btn btn-ghost btn-sm" onClick={() => remove(w.id)}>✕</button>
          </li>
        ))}
      </ul>
      <form className="inline-form" onSubmit={add}>
        <select value={day} onChange={(e) => setDay(e.target.value)}>
          {DAYS.map((d, i) => <option key={i} value={i}>{d}</option>)}
        </select>
        <input type="time" value={start} onChange={(e) => setStart(e.target.value)} required />
        <span className="muted">—</span>
        <input type="time" value={end} onChange={(e) => setEnd(e.target.value)} required />
        <button className="btn btn-primary" type="submit">Добавить</button>
      </form>
    </div>
  );
}
