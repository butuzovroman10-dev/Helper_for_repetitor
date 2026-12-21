# app/services/google_sheets.py
from googleapiclient.discovery import build
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.lesson import Lesson
from app.services.google_auth import get_google_creds

def append_to_sheet(user: User, lesson: Lesson, db: Session):
    if not user.sheet_id or not user.access_token:
        return
    creds = get_google_creds(user, db)
    service = build('sheets', 'v4', credentials=creds)
    values = [[
        lesson.scheduled_time.strftime('%Y-%m-%d'),
        lesson.scheduled_time.strftime('%H:%M'),
        f"{lesson.student.first_name} {lesson.student.last_name}",
        lesson.student.subject,
        lesson.status.value if lesson.status else '',
        lesson.duration_minutes,
        f"{lesson.recurrence_index or ''}/{lesson.recurrence_total or ''}"
    ]]
    body = {'values': values}
    service.spreadsheets().values().append(
        spreadsheetId=user.sheet_id,
        range='Журнал!A:G',
        valueInputOption='USER_ENTERED',
        body=body
    ).execute()