from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, profile, students, lessons, organizer, availability, schedule, public, stats, miniapp
from app.database import engine, Base, ensure_schema
from app.config import ALLOWED_ORIGINS
from app import models  # noqa: F401 — регистрация всех моделей в metadata

Base.metadata.create_all(bind=engine)
ensure_schema()

app = FastAPI(title="TutorCRM API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(profile.router, prefix="/api/profile", tags=["profile"])
app.include_router(students.router, prefix="/api/students", tags=["students"])
app.include_router(lessons.router, prefix="/api/lessons", tags=["lessons"])
app.include_router(organizer.router, prefix="/api/organizer", tags=["organizer"])
app.include_router(availability.router, prefix="/api/availability", tags=["availability"])
app.include_router(schedule.router, prefix="/api/schedule", tags=["schedule"])
app.include_router(public.router, prefix="/api/public", tags=["public"])
app.include_router(stats.router, prefix="/api/stats", tags=["stats"])
app.include_router(miniapp.router, tags=["miniapp"])

# Фоновый приём сообщений Telegram-бота (long polling) в этом же процессе
from app.services.telegram_poller import start_poller
start_poller()

# Раздача собранного фронтенда (SPA) — чтобы на хостинге хватало одного сервиса.
# API-роуты зарегистрированы выше и имеют приоритет над catch-all.
import os
from fastapi import HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

STATIC_DIR = os.getenv(
    "STATIC_DIR",
    os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend-react", "dist")),
)
if os.path.isdir(STATIC_DIR):
    _assets = os.path.join(STATIC_DIR, "assets")
    if os.path.isdir(_assets):
        app.mount("/assets", StaticFiles(directory=_assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        if full_path.split("/")[0] in ("api", "auth", "docs", "openapi.json", "miniapp"):
            raise HTTPException(404)
        candidate = os.path.normpath(os.path.join(STATIC_DIR, full_path))
        if full_path and candidate.startswith(STATIC_DIR) and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))
