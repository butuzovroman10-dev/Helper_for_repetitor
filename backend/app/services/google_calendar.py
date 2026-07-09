# app/services/google_calendar.py
from googleapiclient.discovery import build
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.lesson import Lesson
from app.services.google_auth import get_google_creds
from datetime import timedelta

def create_event(user: User, lesson: Lesson, db: Session):
    creds = get_google_creds(user, db)
    service = build('calendar', 'v3', credentials=creds)
    
    event = {
        'summary': f"{lesson.student.first_name} {lesson.student.last_name}",
        'start': {
            'dateTime': lesson.scheduled_time.isoformat(),
            'timeZone': 'UTC',
        },
        'end': {
            'dateTime': (lesson.scheduled_time + timedelta(minutes=lesson.duration_minutes)).isoformat(),
            'timeZone': 'UTC',
        },
        'description': f"Предмет: {lesson.student.subjects}"
    }
    
    if lesson.google_event_id:
        service.events().update(calendarId='primary', eventId=lesson.google_event_id, body=event).execute()
    else:
        created = service.events().insert(calendarId='primary', body=event).execute()
        lesson.google_event_id = created['id']
        db.commit()