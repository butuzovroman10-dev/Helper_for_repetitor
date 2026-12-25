import { useState } from 'react';

export default function CookieNotice() {
  const [accepted, setAccepted] = useState(
    () => localStorage.getItem('cookie_notice') === '1');
  if (accepted) return null;
  return (
    <div style={{
      position: 'fixed', bottom: 16, left: '50%', transform: 'translateX(-50%)',
      background: 'var(--card-bg, #fff)', color: 'inherit', zIndex: 1000,
      border: '1px solid var(--border, #ccc)', borderRadius: 8, padding: '12px 16px',
      maxWidth: 520, boxShadow: '0 4px 16px rgba(0,0,0,.15)', fontSize: 14,
    }}>
      Мы используем только технические cookie для входа в аккаунт — без рекламы и трекеров.{' '}
      <a href="/privacy" style={{ textDecoration: 'underline' }}>Политика данных</a>
      <button className="btn btn-sm btn-primary" style={{ marginLeft: 12 }}
              onClick={() => { localStorage.setItem('cookie_notice', '1'); setAccepted(true); }}>
        Понятно
      </button>
    </div>
  );
}
