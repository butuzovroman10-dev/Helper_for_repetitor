// routes/auth.js
const express = require('express');
const router = express.Router();

// Используем встроенный fetch (Node 18+) или глобальный fetch, если он есть
// Для Node 16 нужен пакет node-fetch, но лучше обновить Dockerfile до node:18-alpine

router.get('/login', (req, res) => {
  // Если уже есть токен, сразу на дашборд
  if (req.cookies?.token) return res.redirect('/dashboard');
  res.render('login', {
    title: 'Вход',
    additionalScripts: '<script src="/js/auth.js"></script>'
  });
});

router.get('/register', (req, res) => {
  if (req.cookies?.token) return res.redirect('/dashboard');
  res.render('register', {
    title: 'Регистрация',
    additionalScripts: '<script src="/js/auth.js"></script>'
  });
});

// Перенаправление на Google OAuth
router.get('/google', async (req, res) => {
  try {
    const backendUrl = process.env.BACKEND_URL || 'http://backend:8000';
    // Получаем URL авторизации от бэкенда
    const response = await fetch(`${backendUrl}/auth/google/url`);
    if (!response.ok) throw new Error('Backend error');
    const data = await response.json();
    if (data.url) {
      res.redirect(data.url);
    } else {
      res.status(500).render('error', { code: 500, message: 'Не удалось получить URL авторизации' });
    }
  } catch (err) {
    console.error('Google auth error:', err);
    res.status(500).render('error', { code: 500, message: 'Ошибка связи с сервером авторизации' });
  }
});

// Обработка обратного вызова от Google
// Бэкенд должен перенаправить сюда с параметром ?token=...
router.get('/google/callback', (req, res) => {
  const token = req.query.token;
  if (!token) {
    return res.status(400).render('error', { code: 400, message: 'Токен не получен от сервера' });
  }
  // Сохраняем JWT в httpOnly куку
  res.cookie('token', token, {
    httpOnly: true,
    maxAge: 7 * 24 * 60 * 60 * 1000, // 7 дней
    secure: false, // для разработки; в продакшене true при HTTPS
    sameSite: 'lax'
  });
  res.redirect('/dashboard');
});

// Онбординг для новых пользователей
router.get('/onboarding', (req, res) => {
  res.render('onboarding', {
    title: 'Добро пожаловать',
    additionalStyles: '<link rel="stylesheet" href="/css/onboarding.css">'
  });
});

// Выход
router.get('/logout', (req, res) => {
  res.clearCookie('token');
  res.redirect('/auth/login');
});

module.exports = router;