require('dotenv').config();
const express = require('express');
const path = require('path');
const cookieParser = require('cookie-parser');
const { createProxyMiddleware } = require('http-proxy-middleware');

const indexRouter = require('./routes/index');
const authRouter = require('./routes/auth');
const dashboardRouter = require('./routes/dashboard');
const studentsRouter = require('./routes/students');
const lessonsRouter = require('./routes/lessons');
const settingsRouter = require('./routes/settings');

const app = express();

// 1. Парсинг кук
app.use(cookieParser());

// 2. Статика (должна быть до проверок авторизации)
app.use(express.static(path.join(__dirname, 'public')));

// 3. Глобальные переменные для шаблонов
app.use((req, res, next) => {
  res.locals.theme = req.cookies?.theme || '';
  res.locals.additionalStyles = '';
  res.locals.additionalScripts = '';
  next();
});

// 4. Проверка авторизации (единая, с пропуском статики и публичных маршрутов)
app.use((req, res, next) => {
  // Пропускаем статические файлы, публичные страницы и API-запросы
  if (req.path.startsWith('/css') ||
      req.path.startsWith('/js') ||
      req.path.startsWith('/images') ||
      req.path.startsWith('/favicon.ico') ||
      req.path.startsWith('/api') ||                    // <-- добавить эту строку
      ['/', '/auth/login', '/auth/register', '/onboarding'].includes(req.path)) {
    return next();
  }

  const token = req.cookies?.token;
  if (!token) return res.redirect('/auth/login');

  try {
    const payload = JSON.parse(Buffer.from(token.split('.')[1], 'base64').toString());
    req.user = payload;
    next();
  } catch (e) {
    res.redirect('/auth/login');
  }
});

// 5. Прокси для API
app.use('/api', createProxyMiddleware({
  target: process.env.BACKEND_URL || 'http://backend:8000',
  changeOrigin: true,
  pathRewrite: {
    '^/api': ''  // убираем /api из пути перед отправкой на бэкенд
  }
}));

// 6. Глобальный layout (обёртка всех страниц)
app.use((req, res, next) => {
  const originalRender = res.render;
  res.render = function(view, options) {
    const self = this;
    if (view === 'layout') {
      return originalRender.call(self, view, options);
    }
    self.app.render(view, options, (err, html) => {
      if (err) return next(err);
      options.body = html;
      options.additionalStyles = options.additionalStyles || '';
      options.additionalScripts = options.additionalScripts || '';
      options.title = options.title || 'TutorCRM';
      options.theme = res.locals.theme;
      options.req = req;
      originalRender.call(self, 'layout', options);
    });
  };
  next();
});

// 7. Настройка EJS
app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));

// 8. Маршруты
app.use('/', indexRouter);
app.use('/auth', authRouter);
app.use('/dashboard', dashboardRouter);
app.use('/students', studentsRouter);
app.use('/lessons', lessonsRouter);
app.use('/settings', settingsRouter);

// 9. Обработка ошибок
app.use((req, res) => {
  res.status(404).render('error', { code: 404, message: 'Страница не найдена' });
});
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).render('error', { code: 500, message: 'Внутренняя ошибка сервера' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => console.log(`Frontend running on port ${PORT}`));