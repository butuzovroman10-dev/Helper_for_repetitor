// public/js/api.js
const API_BASE = '';  // пустая строка – запросы пойдут на текущий хост

async function apiGet(url) {
  const res = await fetch(API_BASE + url, { credentials: 'include' });
  if (!res.ok) throw { code: res.status, message: res.statusText };
  return res.json();
}

async function apiPost(url, data) {
  const res = await fetch(API_BASE + url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify(data)
  });
  if (!res.ok) throw { code: res.status, message: res.statusText };
  return res.json();
}

async function apiPatch(url, data) {
  const res = await fetch(API_BASE + url, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify(data)
  });
  if (!res.ok) throw { code: res.status, message: res.statusText };
  return res.json();
}

// public/js/api.js
function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
}

async function apiRequest(url, options = {}) {
  const token = getCookie('token');
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  const res = await fetch(url, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ message: res.statusText }));
    throw { code: res.status, message: err.detail || err.message || 'Ошибка' };
  }
  return res.json();
}

const api = {
  get: (url) => apiRequest(url),
  post: (url, data) => apiRequest(url, { method: 'POST', body: JSON.stringify(data) }),
  patch: (url, data) => apiRequest(url, { method: 'PATCH', body: JSON.stringify(data) }),
  delete: (url) => apiRequest(url, { method: 'DELETE' }),
};