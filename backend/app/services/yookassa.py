# app/services/yookassa.py
# Минимальный клиент ЮKassa на stdlib (urllib): создание платежа и проверка статуса.
import base64
import json
import uuid
import urllib.request
from app.config import YOOKASSA_SHOP_ID, YOOKASSA_SECRET_KEY

API = "https://api.yookassa.ru/v3"


def configured() -> bool:
    return bool(YOOKASSA_SHOP_ID and YOOKASSA_SECRET_KEY
                and not YOOKASSA_SHOP_ID.startswith("your_"))


def _request(method: str, path: str, body: dict = None, idempotence: str = None) -> dict:
    auth = base64.b64encode(f"{YOOKASSA_SHOP_ID}:{YOOKASSA_SECRET_KEY}".encode()).decode()
    req = urllib.request.Request(
        API + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/json",
            **({"Idempotence-Key": idempotence} if idempotence else {}),
        })
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())


def create_payment(amount_rub: int, description: str, return_url: str,
                   idempotence_key: str = None) -> dict:
    """Создаёт платёж; ответ содержит confirmation.confirmation_url для плательщика."""
    return _request("POST", "/payments", body={
        "amount": {"value": f"{amount_rub:.2f}", "currency": "RUB"},
        "confirmation": {"type": "redirect", "return_url": return_url},
        "capture": True,
        "description": description[:128],
    }, idempotence=idempotence_key or str(uuid.uuid4()))


def get_payment(yookassa_id: str) -> dict:
    """Статус платежа напрямую из ЮKassa — доверяем только ему, а не телу вебхука."""
    return _request("GET", f"/payments/{yookassa_id}")
