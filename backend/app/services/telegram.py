# app/services/telegram.py
# Минимальный клиент Telegram Bot API без внешних зависимостей.
import json
import urllib.request
from app.config import TELEGRAM_BOT_TOKEN, PUBLIC_BASE_URL

_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


def send_message(chat_id: str, text: str, parse_mode: str = None, reply_markup: dict = None):
    if not TELEGRAM_BOT_TOKEN or not chat_id:
        return
    payload = {"chat_id": chat_id, "text": text}
    if parse_mode:
        payload["parse_mode"] = parse_mode
    if reply_markup:
        payload["reply_markup"] = reply_markup
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{_API}/sendMessage", data=data,
        headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:
        print(f"TG send error: {e}")


def edit_message(chat_id: str, message_id: int, text: str,
                 parse_mode: str = None, reply_markup: dict = None):
    if not TELEGRAM_BOT_TOKEN or not chat_id:
        return
    payload = {"chat_id": chat_id, "message_id": message_id, "text": text}
    if parse_mode:
        payload["parse_mode"] = parse_mode
    if reply_markup:
        payload["reply_markup"] = reply_markup
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{_API}/editMessageText", data=data,
        headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:
        print(f"TG edit error: {e}")


def answer_callback(callback_id: str, text: str = ""):
    if not TELEGRAM_BOT_TOKEN or not callback_id:
        return
    payload = {"callback_query_id": callback_id, "text": text}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{_API}/answerCallbackQuery", data=data,
        headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:
        print(f"TG callback error: {e}")


def get_updates(offset: int = None, timeout: int = 25) -> list:
    if not TELEGRAM_BOT_TOKEN:
        return []
    url = f"{_API}/getUpdates?timeout={timeout}"
    if offset is not None:
        url += f"&offset={offset}"
    try:
        with urllib.request.urlopen(url, timeout=timeout + 5) as resp:
            return json.loads(resp.read())["result"]
    except Exception as e:
        print(f"TG poll error: {e}")
        return []


def webapp_keyboard(button_text: str = "Открыть TutorCRM") -> dict:
    """Inline-клавиатура со ссылкой на сайт."""
    return {"inline_keyboard": [[{"text": f"🌐 {button_text}", "url": PUBLIC_BASE_URL}]]}
