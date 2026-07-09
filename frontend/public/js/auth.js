// public/js/auth.js
document.addEventListener('DOMContentLoaded', () => {
  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');
  const googleBtn = document.getElementById('google-login-btn');

  // Локальный вход
  if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = e.target.email.value.trim();
      const password = e.target.password.value;
      if (!email || !password) {
        showToast('Заполните все поля', 'error');
        return;
      }
      try {
        const data = await api.post('/api/auth/login', { email, password });
        document.cookie = `token=${data.access_token}; path=/; max-age=604800; SameSite=Lax`; // 7 дней
        showToast('Успешный вход', 'success');
        setTimeout(() => { window.location.href = '/dashboard'; }, 500);
      } catch (err) {
        showToast(`Ошибка: ${err.message}`, 'error');
      }
    });
  }

  // Регистрация
  if (registerForm) {
    registerForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const payload = {
        email: e.target.email.value.trim(),
        password: e.target.password.value,
        first_name: e.target.first_name.value.trim(),
        last_name: e.target.last_name.value.trim(),
        is_organizer: e.target.is_organizer.checked,
      };
      if (!payload.email || !payload.password || !payload.first_name || !payload.last_name) {
        showToast('Заполните обязательные поля', 'error');
        return;
      }
      try {
        const data = await api.post('/api/auth/register', payload);
        document.cookie = `token=${data.access_token}; path=/; max-age=604800; SameSite=Lax`;
        showToast('Регистрация прошла успешно', 'success');
        setTimeout(() => { window.location.href = '/onboarding'; }, 500);
      } catch (err) {
        showToast(`Ошибка: ${err.message}`, 'error');
      }
    });
  }

  // Google OAuth (если кнопка существует)
  if (googleBtn) {
    googleBtn.addEventListener('click', async () => {
      try {
        const res = await fetch('/api/auth/google/url'); // или /auth/google/url, смотря как настроен прокси
        const data = await res.json();
        window.location.href = data.url;
      } catch (err) {
        showToast('Не удалось получить URL для Google', 'error');
      }
    });
  }
});