import { useState, useEffect } from 'react';
import { api, logout as apiLogout } from '../api.js';

export default function Settings() {
  const [profile, setProfile] = useState(null);
  const [sheetId, setSheetId] = useState('');
  const [notifyEnabled, setNotifyEnabled] = useState(false);
  const [notifyMinutes, setNotifyMinutes] = useState(30);
  const [parentHours, setParentHours] = useState(24);
  const [minNotice, setMinNotice] = useState(24);
  const [maxPerMonth, setMaxPerMonth] = useState(4);
  const [tgCode, setTgCode] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [digestResult, setDigestResult] = useState('');

  const load = async () => {
    try {
      const p = await api.get('/api/profile/');
      setProfile(p);
      setSheetId(p.sheet_id || '');
      setNotifyEnabled(p.notify_enabled);
      setNotifyMinutes(p.notify_minutes);
      setParentHours(p.parent_notify_hours ?? 24);
      setMinNotice(p.reschedule_min_notice_hours);
      setMaxPerMonth(p.reschedule_max_per_month);
    } catch (e) {
      setError(e.message);
    }
  };

  useEffect(() => { load(); }, []);

  const saveSheet = async () => {
    try {
      await api.put(`/api/profile/sheet?sheet_id=${encodeURIComponent(sheetId)}`);
      setNotice('Сохранено');
    } catch (e) { setError(e.message); }
  };

  const saveNotifications = async (enabled, minutes) => {
    try {
      await api.put(`/api/profile/notifications?enabled=${enabled}&minutes=${minutes}`);
      setNotice('Сохранено');
    } catch (e) { setError(e.message); }
  };

  const saveParentHours = async () => {
    try {
      await api.put(`/api/profile/parent-notify?hours=${Number(parentHours)}`);
      setNotice('Сохранено');
    } catch (e) { setError(e.message); }
  };

  const genCode = async () => {
    try {
      const res = await api.post('/api/profile/telegram/code');
      setTgCode(res.code);
    } catch (e) { setError(e.message); }
  };

  const saveRules = async () => {
    try {
      await api.put(`/api/profile/reschedule-rules?min_notice_hours=${Number(minNotice)}&max_per_month=${Number(maxPerMonth)}`);
      setNotice('Сохранено');
    } catch (e) { setError(e.message); }
  };

  const sendDigest = async () => {
    try {
      const r = await api.post('/api/profile/digest');
      setDigestResult(r.teacher
        ? 'Сводка отправлена вам и родителям (если они писали боту)'
        : 'Сводка отправлена. Учителю не пришла — проверьте привязку Telegram.');
    } catch (e) { setError(e.message); }
  };

  if (!profile) return <div>{error || 'Загрузка…'}</div>;

  return (
    <div>
      <h1>Настройки</h1>
      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      <div className="card">
        <h2>Профиль</h2>
        <p>{profile.first_name} {profile.last_name} · {profile.email}</p>
      </div>

      <div className="card">
        <h2>Google Таблица (журнал)</h2>
        <p className="muted">ID таблицы, куда записываются проведённые и отменённые занятия.</p>
        <div className="inline-form">
          <input className="grow" placeholder="1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms"
                 value={sheetId} onChange={(e) => setSheetId(e.target.value)} />
          <button className="btn" onClick={saveSheet}>Сохранить</button>
        </div>
      </div>

      <div className="card">
        <h2>Уведомления о занятиях</h2>
        <div className="inline-form">
          <label className="checkbox">
            <input type="checkbox" checked={notifyEnabled}
                   onChange={(e) => { setNotifyEnabled(e.target.checked); saveNotifications(e.target.checked, notifyMinutes); }} />
            Напоминать в Telegram
          </label>
          <label>за
            <input type="number" min={5} max={1440} value={notifyMinutes} style={{ width: 80 }}
                   onChange={(e) => setNotifyMinutes(e.target.value)}
                   onBlur={() => saveNotifications(notifyEnabled, notifyMinutes)} />
            минут
          </label>
          <label>родителю за
            <input type="number" min={0} max={168} value={parentHours} style={{ width: 70 }}
                   onChange={(e) => setParentHours(e.target.value)}
                   onBlur={saveParentHours} />
            часов (0 — не слать)
          </label>
        </div>
      </div>

      <div className="card">
        <h2>Правила переноса занятий</h2>
        <p className="muted">Ученик переносит занятие по публичной ссылке. Здесь — защита от хаоса:
           поздний перенос и лимит в месяц. 0 — без ограничения.</p>
        <div className="inline-form">
          <label>Не позднее чем за
            <input type="number" min={0} max={720} value={minNotice} style={{ width: 90 }}
                   onChange={(e) => setMinNotice(e.target.value)} onBlur={saveRules} />
            часов до урока
          </label>
          <label>Максимум
            <input type="number" min={0} max={31} value={maxPerMonth} style={{ width: 70 }}
                   onChange={(e) => setMaxPerMonth(e.target.value)} onBlur={saveRules} />
            переносов в месяц
          </label>
        </div>
      </div>

      <div className="card">
        <h2>Недельная сводка</h2>
        <p className="muted">Каждый понедельник в 18:00 бот присылает вам (и родителям, кто писал боту)
           сводку: проведённые занятия, ДЗ, прогресс по темам и сумму к оплате.</p>
        <div className="inline-form">
          <button className="btn" onClick={sendDigest}>Отправить сводку сейчас</button>
          {digestResult && <span className="muted">{digestResult}</span>}
        </div>
      </div>

      <div className="card">
        <h2>Telegram</h2>
        {profile.telegram_connected ? (
          <p>✅ Бот подключён — сюда приходят напоминания и уведомления о переносах.</p>
        ) : (
          <>
            <p className="muted">
              1. Нажмите «Сгенерировать код». 2. Напишите вашему боту в Telegram команду
              <code> /link КОД</code>. 3. Готово.
            </p>
            <div className="inline-form">
              <button className="btn" onClick={genCode}>Сгенерировать код</button>
              {tgCode && <code className="link-code">{tgCode}</code>}
            </div>
          </>
        )}
      </div>

      <div className="card">
        <h2>Данные и аккаунт</h2>
        <p className="muted">По 152-ФЗ вы можете удалить аккаунт и все персональные данные
          (ученики, занятия, окна) без возможности восстановления.
          См. также <a href="/privacy">политику обработки данных</a>.</p>
        <button className="btn btn-ghost" style={{ color: '#b3402a' }} onClick={async () => {
          if (!window.confirm('Удалить аккаунт и ВСЕ данные безвозвратно?')) return;
          try {
            await api.delete('/api/profile/');
            await apiLogout();
            window.location.href = '/login';
          } catch (e) { setError(e.message); }
        }}>🗑 Удалить аккаунт и все данные</button>
      </div>
    </div>
  );
}
