# app/api/lessons.py
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.lesson import Lesson, LessonStatus
from app.schemas.lesson import LessonCreate, LessonOut, LessonStatusUpdate, LessonUpdate, BulkLessonUpdate
from app.services.lesson_service import create_lesson, update_lesson_status
from app.tasks.google_tasks import sync_lesson_to_google
from app.tasks.dispatch import safe_delay
from app.utils.security import get_current_user  # depends
import uuid

router = APIRouter()

@router.get("/", response_model=list[LessonOut])
def list_lessons(start: str = None, end: str = None, db: Session = Depends(get_db), user = Depends(get_current_user)):
    query = db.query(Lesson).filter(Lesson.user_id == user.id)
    if start:
        query = query.filter(Lesson.scheduled_time >= start)
    if end:
        query = query.filter(Lesson.scheduled_time <= end)
    return query.order_by(Lesson.scheduled_time).all()

@router.post("/", response_model=list[LessonOut])
def create_lessons(data: LessonCreate, db: Session = Depends(get_db), user = Depends(get_current_user)):
    try:
        return create_lesson(str(user.id), data, db)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.patch("/{lesson_id}/status", response_model=LessonOut)
def update_status(lesson_id: str, data: LessonStatusUpdate, db: Session = Depends(get_db), user = Depends(get_current_user)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id, Lesson.user_id == user.id).first()
    if not lesson:
        raise HTTPException(404, "Lesson not found")
    try:
        update_lesson_status(lesson, data.action, db)
    except ValueError as e:
        raise HTTPException(400, str(e))
    db.refresh(lesson)
    return lesson

@router.patch("/bulk")
def bulk_update(data: BulkLessonUpdate, db: Session = Depends(get_db), user = Depends(get_current_user)):
    lessons = db.query(Lesson).filter(Lesson.id.in_(data.lesson_ids), Lesson.user_id == user.id).all()
    if len(lessons) != len(data.lesson_ids):
        raise HTTPException(404, "Some lessons not found")
    try:
        for lesson in lessons:
            update_lesson_status(lesson, data.action, db)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"updated": len(lessons)}

@router.patch("/{lesson_id}", response_model=LessonOut)
def update_lesson(lesson_id: str, data: LessonUpdate, db: Session = Depends(get_db), user = Depends(get_current_user)):
    """Перенос блока или изменение длительности (из календаря)."""
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id, Lesson.user_id == user.id).first()
    if not lesson:
        raise HTTPException(404, "Lesson not found")
    if data.scheduled_time is not None:
        if data.scheduled_time < datetime.now():
            raise HTTPException(400, "Нельзя переносить занятие в прошлое")
        lesson.scheduled_time = data.scheduled_time.replace(tzinfo=None)
        lesson.notified = False  # напоминания после переноса придут заново
        lesson.parent_notified = False
    if data.duration_minutes is not None:
        if data.duration_minutes < 15:
            raise HTTPException(400, "Минимальная длительность — 15 минут")
        lesson.duration_minutes = data.duration_minutes
    if data.paid is not None:
        lesson.paid = data.paid
    db.commit()
    db.refresh(lesson)
    safe_delay(sync_lesson_to_google, str(user.id), str(lesson.id))
    return lesson


_STATUS_LABELS = {
    "scheduled": "Запланировано",
    "conducted": "Проведено",
    "cancelled_teacher": "Отменено (преподаватель)",
    "cancelled_student": "Отменено (ученик)",
    "missed_teacher": "Пропуск (преподаватель)",
}

@router.get("/export.xlsx")
def export_journal(start: str = None, end: str = None,
                   db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Экспорт журнала занятий в Excel (.xlsx)."""
    from io import BytesIO
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from fastapi.responses import StreamingResponse

    query = db.query(Lesson).filter(Lesson.user_id == user.id)
    if start:
        query = query.filter(Lesson.scheduled_time >= start)
    if end:
        query = query.filter(Lesson.scheduled_time <= end)
    lessons = query.order_by(Lesson.scheduled_time).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Журнал занятий"
    headers = ["Дата", "Время", "Ученик", "Предмет", "Класс", "Минут",
               "Статус", "Ставка, ₽", "Оплачено"]
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="B3402A")
    total_price = 0
    unpaid_sum = 0
    for l in lessons:
        s = l.student
        price = s.price or 0
        conducted = l.status == LessonStatus.conducted
        if conducted:
            total_price += price
            if not l.paid:
                unpaid_sum += price
        ws.append([
            l.scheduled_time.strftime("%d.%m.%Y"),
            l.scheduled_time.strftime("%H:%M"),
            f"{s.first_name} {s.last_name or ''}".strip(),
            s.subject or "",
            s.grade or "",
            l.duration_minutes or 60,
            _STATUS_LABELS.get(l.status.value if hasattr(l.status, "value") else l.status, str(l.status)),
            price if conducted else "",
            "Да" if l.paid else ("Нет" if conducted else ""),
        ])
    ws.append([])
    ws.append(["", "", "", "", "", "", "Начислено всего, ₽", total_price, ""])
    ws.append(["", "", "", "", "", "", "К оплате, ₽", unpaid_sum, ""])
    for row in (ws.max_row - 1, ws.max_row):
        ws.cell(row=row, column=7).font = Font(bold=True)
        ws.cell(row=row, column=8).font = Font(bold=True)
    for col, w in zip("ABCDEFGHI", (12, 8, 22, 14, 8, 8, 24, 10, 10)):
        ws.column_dimensions[col].width = w

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    filename = f"journal_{datetime.now().strftime('%Y%m%d')}.xlsx"
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )