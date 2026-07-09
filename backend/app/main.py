from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, profile, students, lessons, organizer
from app.database import engine, Base

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TutorCRM API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(profile.router, prefix="/api/profile", tags=["profile"])
app.include_router(students.router, prefix="/api/students", tags=["students"])
app.include_router(lessons.router, prefix="/api/lessons", tags=["lessons"])
app.include_router(organizer.router, prefix="/api/organizer", tags=["organizer"])