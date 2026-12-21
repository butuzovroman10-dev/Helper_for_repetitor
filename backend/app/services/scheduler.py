# app/services/scheduler.py
"""
Планировщик: составляет расписание на пересечении окон доступности
преподавателя и ученика, избегая уже занятых слотов.
"""
from datetime import datetime, timedelta, date, time as dtime
from sqlalchemy.orm import Session
from app.models.lesson import Lesson, LessonStatus
from app.models.availability import AvailabilityWindow


def intersect_windows(teacher_windows: list, student_windows: list) -> dict:
    """
    Пересечение окон по дням недели.
    Возвращает {day_of_week: [(start_time, end_time), ...]} — общие свободные интервалы.
    """
    result: dict = {}
    for tw in teacher_windows:
        for sw in student_windows:
            if sw.day_of_week != tw.day_of_week:
                continue
            start = max(tw.start_time, sw.start_time)
            end = min(tw.end_time, sw.end_time)
            if start < end:
                result.setdefault(tw.day_of_week, []).append((start, end))
    for day in result:
        result[day].sort()
    return result


def _busy_intervals(lessons: list, day: date) -> list:
    """Занятые интервалы [(start, end)] в конкретный день (учитываются только активные уроки)."""
    busy = []
    day_start = datetime.combine(day, dtime.min)
    day_end = day_start + timedelta(days=1)
    for l in lessons:
        if l.status != LessonStatus.scheduled:
            continue
        start = l.scheduled_time
        end = start + timedelta(minutes=l.duration_minutes)
        if start < day_end and end > day_start:
            busy.append((start, end))
    busy.sort()
    return busy


def find_slot(day: date, windows: list, busy: list, duration_min: int) -> datetime | None:
    """Первый свободный слот длительности duration_min внутри окон дня."""
    duration = timedelta(minutes=duration_min)
    for start_t, end_t in windows:
        cursor = datetime.combine(day, start_t)
        end_dt = datetime.combine(day, end_t)
        while cursor + duration <= end_dt:
            conflict_end = None
            for b_start, b_end in busy:
                if cursor < b_end and cursor + duration > b_start:
                    conflict_end = b_end
                    break
            if conflict_end is None:
                return cursor
            cursor = conflict_end  # прыгаем за конец конфликтного занятия
    return None


def generate_schedule(user, student, db: Session, weeks: int = 4,
                      lessons_per_week: int = 1, duration_minutes: int = 60) -> list:
    """
    Генерирует серию занятий: по каждой неделе размещает lessons_per_week уроков
    в первые свободные слоты пересечения окон. Начало — со следующего дня.
    """
    teacher_windows = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.user_id == user.id).all()
    student_windows = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.student_id == student.id).all()
    if not teacher_windows:
        raise ValueError("У преподавателя не заданы окна доступности")
    if not student_windows:
        raise ValueError("У ученика не заданы окна доступности")

    common = intersect_windows(teacher_windows, student_windows)
    if not common:
        raise ValueError("Нет общих окон доступности — расписание составить нельзя")

    start_day = date.today() + timedelta(days=1)
    end_day = start_day + timedelta(weeks=weeks)

    existing = db.query(Lesson).filter(
        Lesson.user_id == user.id,
        Lesson.scheduled_time >= datetime.combine(start_day, dtime.min),
        Lesson.scheduled_time <= datetime.combine(end_day, dtime.max),
    ).all()

    created = []
    for week in range(weeks):
        placed = 0
        for offset in range(7):
            if placed >= lessons_per_week:
                break
            day = start_day + timedelta(days=week * 7 + offset)
            windows = common.get(day.weekday())
            if not windows:
                continue
            busy = _busy_intervals(existing, day)
            slot = find_slot(day, windows, busy, duration_minutes)
            if slot:
                lesson = Lesson(
                    student_id=student.id,
                    user_id=user.id,
                    scheduled_time=slot,
                    duration_minutes=duration_minutes,
                )
                db.add(lesson)
                db.flush()
                created.append(lesson)
                existing.append(lesson)
                placed += 1

    if not created:
        raise ValueError("Свободных слотов в общих окнах не найдено")

    total = len(created)
    for i, lesson in enumerate(created):
        lesson.recurrence_index = i + 1
        lesson.recurrence_total = total
    db.commit()

    from app.tasks.google_tasks import sync_lesson_to_google
    from app.tasks.dispatch import safe_delay
    for lesson in created:
        db.refresh(lesson)
        safe_delay(sync_lesson_to_google, str(user.id), str(lesson.id))
    return created


def propose_slots(user, student, db: Session, lesson: Lesson, count: int = 6) -> list:
    """
    Предлагает альтернативные слоты для переноса урока:
    ближайшие свободные слоты в пересечении окон (следующие 14 дней).
    """
    teacher_windows = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.user_id == user.id).all()
    student_windows = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.student_id == student.id).all()
    common = intersect_windows(teacher_windows, student_windows)
    if not common:
        return []

    today = date.today()
    now = datetime.now()
    existing = db.query(Lesson).filter(
        Lesson.user_id == user.id,
        Lesson.status == LessonStatus.scheduled,
        Lesson.id != lesson.id,
        Lesson.scheduled_time >= datetime.combine(today, dtime.min),
        Lesson.scheduled_time <= datetime.combine(today + timedelta(days=14), dtime.max),
    ).all()

    slots = []
    for offset in range(14):
        day = today + timedelta(days=offset)
        windows = common.get(day.weekday())
        if not windows:
            continue
        busy = _busy_intervals(existing, day)
        slot = find_slot(day, windows, busy, lesson.duration_minutes)
        # не предлагаем слоты в прошлом (например, начало сегодняшнего окна уже прошло)
        if slot and slot > now:
            slots.append(slot)
            if len(slots) >= count:
                break
    return slots


def validate_slot(user, student, db: Session, start: datetime,
                  duration_minutes: int, exclude_lesson_id=None) -> bool:
    """Проверяет, что слот попадает в окна обоих и не конфликтует с занятиями преподавателя."""
    duration = timedelta(minutes=duration_minutes)
    end = start + duration

    def in_windows(windows) -> bool:
        for w in windows:
            if w.day_of_week != start.weekday():
                continue
            w_start = datetime.combine(start.date(), w.start_time)
            w_end = datetime.combine(start.date(), w.end_time)
            if start >= w_start and end <= w_end:
                return True
        return False

    teacher_windows = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.user_id == user.id).all()
    student_windows = db.query(AvailabilityWindow).filter(
        AvailabilityWindow.student_id == student.id).all()
    if not in_windows(teacher_windows) or not in_windows(student_windows):
        return False

    query = db.query(Lesson).filter(
        Lesson.user_id == user.id,
        Lesson.status == LessonStatus.scheduled,
        Lesson.scheduled_time < end,
        Lesson.scheduled_time + timedelta(minutes=60) > start,  # грубая фильтрация
    )
    for other in query.all():
        if exclude_lesson_id and other.id == exclude_lesson_id:
            continue
        other_end = other.scheduled_time + timedelta(minutes=other.duration_minutes)
        if start < other_end and end > other.scheduled_time:
            return False
    return True
