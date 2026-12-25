# app/utils/firewall.py
# Прикладной файрвол (WAF): rate limiting по IP, автобан за флуд,
# ручной чёрный список, лимит размера тела, security-заголовки.
# Счётчики — в Redis (прод), при его отсутствии — в памяти процесса.
import os
import time
import threading
from fastapi import Request
from fastapi.responses import JSONResponse

# Лимиты (запросов за окно)
LIMITS = [
    # (префикс пути, лимит, окно в секундах) — порядок важен, первое совпадение
    ("/auth/login", 10, 60),        # брутфорс паролей
    ("/auth/register", 5, 300),     # массовая регистрация
    ("/api/miniapp/auth", 10, 60),
    ("/api/public/", 30, 60),       # публичные ссылки переноса
    ("", 180, 60),                  # всё остальное
]
MAX_BODY = 1_000_000                # 1 МБ
BAN_THRESHOLD = 6                   # столько «сработок лимита» подряд → бан
BAN_SECONDS = 3600                  # бан на час
BLOCKED_IPS = {ip.strip() for ip in os.getenv("BLOCKED_IPS", "").split(",") if ip.strip()}

_redis = None
try:
    import redis
    from app.config import REDIS_URL
    _redis = redis.Redis.from_url(REDIS_URL, socket_timeout=1, socket_connect_timeout=1)
except Exception:
    _redis = None

_local = {}
_local_lock = threading.Lock()


def _incr(key: str, window: int) -> int:
    """INCR с истечением окна; возвращает текущее значение счётчика."""
    if _redis is not None:
        try:
            pipe = _redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, window, nx=True)
            return pipe.execute()[0]
        except Exception:
            pass  # Redis недоступ — работаем на памяти
    now = time.time()
    with _local_lock:
        ts, count = _local.get(key, (now, 0))
        if now - ts >= window:
            ts, count = now, 0
        count += 1
        _local[key] = (ts, count)
        return count


def client_ip(request: Request) -> str:
    # Railway/прокси кладут реальный IP в X-Forwarded-For
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def firewall_middleware(request: Request, call_next):
    path = request.url.path
    ip = client_ip(request)

    if ip in BLOCKED_IPS:
        return JSONResponse({"detail": "Forbidden"}, status_code=403)

    if path not in ("/docs", "/openapi.json") and not path.startswith("/assets"):
        if _is_banned(ip):
            return JSONResponse({"detail": "IP временно заблокирован за флуд"}, status_code=403)

        for prefix, limit, window in LIMITS:
            if path.startswith(prefix):
                count = _incr(f"fw:rl:{prefix}:{ip}", window)
                if count > limit:
                    strikes = _incr(f"fw:strikes:{ip}", 600)
                    if strikes >= BAN_THRESHOLD:
                        _incr(f"fw:banned:{ip}", BAN_SECONDS)
                    return JSONResponse(
                        {"detail": "Слишком много запросов, попробуйте позже"},
                        status_code=429, headers={"Retry-After": str(window)})
                break

        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > MAX_BODY:
            return JSONResponse({"detail": "Слишком большой запрос"}, status_code=413)

    response = await call_next(request)
    h = response.headers
    h["X-Content-Type-Options"] = "nosniff"
    h["Referrer-Policy"] = "strict-origin-when-cross-origin"
    h["X-XSS-Protection"] = "0"
    if path.startswith("/miniapp"):
        # Telegram Web открывает Mini App в iframe на своём домене
        h["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' https://telegram.org; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; "
            "frame-ancestors 'self' https://*.telegram.org https://*.telegram.me")
    else:
        h["X-Frame-Options"] = "DENY"
        h["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; "
            "connect-src 'self'; frame-ancestors 'none'")
    return response


def _is_banned(ip: str) -> bool:
    if _redis is not None:
        try:
            return bool(_redis.exists(f"fw:banned:{ip}"))
        except Exception:
            pass
    return _local.get(f"fw:banned:{ip}", (0, 0))[1] > 0
