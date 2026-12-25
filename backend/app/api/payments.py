# app/api/payments.py
# Приём оплаты через ЮKassa: ссылка на оплату занятия, вебхук, синхронизация статуса.
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.student import Student
from app.models.lesson import Lesson
from app.models.payment import Payment
from app.services import yookassa
from app.utils.security import get_current_user
from app.config import PUBLIC_BASE_URL

router = APIRouter()


def _own_student(db: Session, user: User, student_id: str) -> Student:
    s = db.query(Student).filter(Student.id == student_id, Student.user_id == user.id).first()
    if not s:
        raise HTTPException(404, "Ученик не найден")
    return s


def _apply_succeeded(db: Session, payment: Payment):
    """Идемпотентно отмечает платёж и занятие оплаченными."""
    if payment.status == "succeeded":
        return
    payment.status = "succeeded"
    payment.paid_at = datetime.utcnow()
    if payment.lesson_id:
        lesson = db.query(Lesson).filter(Lesson.id == payment.lesson_id).first()
        if lesson:
            lesson.paid = True
    db.commit()
    # Уведомление преподавателю в Telegram (если привязан)
    try:
        from app.models.user import User as U
        teacher = db.query(U).filter(U.id == payment.user_id).first()
        if teacher and teacher.telegram_chat_id:
            from app.services.telegram import send_message
            send_message(teacher.telegram_chat_id,
                         f"💳 Получена оплата {payment.amount} ₽ — {payment.description}")
    except Exception:
        pass


@router.post("/")
def create(student_id: str, lesson_id: str = None,
           db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Создать ссылку на оплату для ученика/занятия (сумма = ставка ученика)."""
    if not yookassa.configured():
        raise HTTPException(503, "ЮKassa не настроена: задайте YOOKASSA_SHOP_ID и YOOKASSA_SECRET_KEY")
    student = _own_student(db, user, student_id)
    if not student.price:
        raise HTTPException(400, "У ученика не указана стоимость занятия")
    lesson = None
    if lesson_id:
        lesson = db.query(Lesson).filter(Lesson.id == lesson_id,
                                         Lesson.student_id == student.id).first()
        if not lesson:
            raise HTTPException(404, "Занятие не найдено")
    when = lesson.scheduled_time.strftime("%d.%m.%Y") if lesson else "занятия"
    description = f"Оплата: {student.first_name} {student.last_name or ''}, {student.subject or ''}, {when}"
    payment = Payment(user_id=user.id, student_id=student.id,
                      lesson_id=lesson.id if lesson else None,
                      amount=student.price, description=description.strip())
    db.add(payment)
    db.commit()
    db.refresh(payment)
    try:
        yk = yookassa.create_payment(
            amount_rub=student.price, description=description,
            return_url=f"{PUBLIC_BASE_URL}/lessons",
            idempotence_key=str(payment.id))
    except Exception as e:
        db.delete(payment)
        db.commit()
        raise HTTPException(502, f"Ошибка ЮKassa: {e}")
    payment.yookassa_id = yk["id"]
    payment.payment_url = yk["confirmation"]["confirmation_url"]
    db.commit()
    return {"payment_id": str(payment.id), "url": payment.payment_url,
            "amount": payment.amount}


@router.get("/")
def list_payments(student_id: str = None, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    q = db.query(Payment).filter(Payment.user_id == user.id)
    if student_id:
        q = q.filter(Payment.student_id == student_id)
    rows = q.order_by(Payment.created_at.desc()).limit(100).all()
    return [{"id": str(p.id), "student_id": str(p.student_id),
             "lesson_id": str(p.lesson_id) if p.lesson_id else None,
             "amount": p.amount, "status": p.status, "url": p.payment_url,
             "description": p.description,
             "created_at": p.created_at.isoformat() if p.created_at else None}
            for p in rows]


@router.post("/{payment_id}/sync")
def sync_payment(payment_id: str, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    """Ручная проверка статуса (если вебхук не настроен)."""
    p = db.query(Payment).filter(Payment.id == payment_id, Payment.user_id == user.id).first()
    if not p or not p.yookassa_id:
        raise HTTPException(404, "Платёж не найден")
    if not yookassa.configured():
        raise HTTPException(503, "ЮKassa не настроена")
    yk = yookassa.get_payment(p.yookassa_id)
    if yk.get("status") == "succeeded":
        _apply_succeeded(db, p)
    else:
        p.status = yk.get("status", p.status)
        db.commit()
    return {"status": p.status}


@router.post("/webhook")
async def webhook(request: Request, db: Session = Depends(get_db)):
    """Вебхук ЮKassa. Телу не доверяем: статус перепроверяем через API магазина."""
    if not yookassa.configured():
        raise HTTPException(503, "ЮKassa не настроена")
    data = await request.json()
    yk_id = (data.get("object") or {}).get("id")
    if not yk_id:
        raise HTTPException(400, "Нет id платежа")
    p = db.query(Payment).filter(Payment.yookassa_id == yk_id).first()
    if not p:
        return {"status": "ignored"}  # чужой/неизвестный платёж
    yk = yookassa.get_payment(yk_id)
    if yk.get("status") == "succeeded" and yk.get("paid"):
        _apply_succeeded(db, p)
    elif yk.get("status") == "canceled":
        p.status = "canceled"
        db.commit()
    return {"status": "ok"}
