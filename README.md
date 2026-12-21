# Helper_for_repetitor (TutorCRM)

Помощник репетитора: ученики, расписание, автопланировщик и уведомления в Telegram.

## Возможности

- **Окна доступности** — преподаватель и ученик задают дни/часы, когда могут заниматься.
- **Автопланировщик** — составляет серию занятий на пересечении окон, избегая занятых слотов (`POST /api/schedule/generate`).
- **Перенос занятий учеником** — публичная ссылка (`/reschedule/<токен>`) без входа; ученик выбирает новое время из свободных слотов, преподавателю приходит уведомление в Telegram.
- **Telegram-бот** — напоминания о занятиях, уведомления о переносах и новых расписаниях. Привязка: в настройках генерируется код, боту отправляется `/link КОД`.
- **Google-интеграция** — события в Calendar (часовой пояс Europe/Moscow) и журнал в Sheets.

## Запуск (Docker)

```bash
docker compose up --build
```

Фронтенд: http://localhost:5173, API: http://localhost:8000/docs.

Сервисы: `db` (Postgres), `redis`, `backend` (FastAPI), `worker` (Celery), `beat` (периодические задачи: опрос Telegram и напоминания), `frontend` (React + nginx).

## Локальная разработка

```bash
# backend (нужны Postgres и Redis; без Redis задачи просто пропускаются)
cd backend && uvicorn app.main:app --reload

# frontend
cd frontend-react && npm install && npm run dev   # http://localhost:5173
```

## Переменные окружения (backend/.env)

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | PostgreSQL, например `postgresql://tutor:tutor@localhost:5432/tutor_db` |
| `REDIS_URL` | Redis для Celery |
| `JWT_SECRET` | секрет подписи JWT |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | Google OAuth (Calendar + Sheets) |
| `ENCRYPTION_KEY` | ключ Fernet для токенов Google |
| `TELEGRAM_BOT_TOKEN` | токен бота от @BotFather |
| `PUBLIC_BASE_URL` | публичный URL фронтенда (для редиректа после Google OAuth) |
| `ALLOWED_ORIGINS` | origins для CORS, через запятую |
| `CELERY_EAGER` | `1` — выполнять фоновые задачи синхронно (без Redis) |

## Структура

- `backend/` — FastAPI: `api/` (роутеры), `models/`, `services/` (планировщик, Telegram, Google), `tasks/` (Celery)
- `frontend-react/` — React + Vite (SPA; старый EJS-фронтенд в `frontend/` оставлен для истории)
- `backend/e2e_test.py` — end-to-end проверка API (нужен запущенный backend)
