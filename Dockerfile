# Единый образ TutorCRM: собираем React-фронт и отдаём его через FastAPI.
# Сборка:  docker build -t tutorcrm .
# Запуск:  docker run -p 8000:8000 --env-file backend/.env tutorcrm

# --- Этап 1: сборка фронтенда ---
FROM node:20-alpine AS frontend
WORKDIR /front
COPY frontend-react/package.json frontend-react/package-lock.json ./
RUN npm ci
COPY frontend-react/ .
RUN npm run build

# --- Этап 2: backend + статика ---
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY --from=frontend /front/dist ./static
ENV STATIC_DIR=/app/static
# Render и другие PaaS передают порт через $PORT
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
