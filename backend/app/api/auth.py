import json
from fastapi import APIRouter, HTTPException, Depends, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin
from app.utils.security import hash_password, verify_password, create_access_token, COOKIE_NAME

# httpOnly-cookie на 7 дней — токен недоступен JS (защита от XSS-угона)
def _set_auth_cookie(response: Response, token: str):
    from app.config import PUBLIC_BASE_URL
    response.set_cookie(
        COOKIE_NAME, token,
        max_age=7 * 24 * 3600,
        httponly=True,
        samesite="lax",
        secure=PUBLIC_BASE_URL.startswith("https://"),  # в проде (HTTPS) — Secure
    )
from app.services.google_auth import save_google_tokens
from app.config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, PUBLIC_BASE_URL, BACKEND_PUBLIC_URL

router = APIRouter()

# Регистрация локального пользователя
@router.post("/register")
def register(data: UserCreate, response: Response, db: Session = Depends(get_db)):
    if not data.consent:
        raise HTTPException(400, "Для регистрации необходимо согласие на обработку персональных данных")
    if len(data.password) < 8:
        raise HTTPException(400, "Пароль должен быть не короче 8 символов")
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(400, "Этот email уже зарегистрирован")
    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        first_name=data.first_name,
        last_name=data.last_name,
        is_organizer=data.is_organizer
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(str(user.id))
    _set_auth_cookie(response, token)
    return {"access_token": token}

# Вход локального пользователя
@router.post("/login")
def login(data: UserLogin, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not user.password_hash or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Неверный email или пароль")
    token = create_access_token(str(user.id))
    _set_auth_cookie(response, token)
    return {"access_token": token}

# Выход — снимаем httpOnly-cookie
@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME)
    return {"status": "ok"}

# Google OAuth
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/spreadsheets",
    "openid", "email", "profile",
]


def _google_flow() -> Flow:
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET \
            or GOOGLE_CLIENT_ID.startswith("your_"):
        raise HTTPException(503, "Вход через Google не настроен на сервере. "
                                 "Войдите по email и паролю.")
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=GOOGLE_SCOPES,
    )
    flow.redirect_uri = f"{BACKEND_PUBLIC_URL}/auth/google/callback"
    return flow


@router.get("/google/url")
def google_auth_url():
    flow = _google_flow()
    authorization_url, state = flow.authorization_url(prompt="consent")
    return {"url": authorization_url}

@router.get("/google/callback")
def google_callback(code: str, db: Session = Depends(get_db)):
    """
    Обрабатывает колбэк от Google OAuth2.
    1. Обменивает code на токены.
    2. Получает профиль пользователя.
    3. Создаёт или обновляет пользователя в БД.
    4. Генерирует JWT.
    5. Перенаправляет на фронтенд с JWT в параметре.
    """
    try:
        # 1. Обмен кода на токены
        flow = _google_flow()
        flow.fetch_token(code=code)
        credentials = flow.credentials
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Ошибка получения токена: {str(e)}")

    try:
        # 2. Получение информации о пользователе
        user_info_service = build('oauth2', 'v2', credentials=credentials)
        user_info = user_info_service.userinfo().get().execute()
        google_id = user_info.get('id')
        email = user_info.get('email')
        first_name = user_info.get('given_name', '')
        last_name = user_info.get('family_name', '')
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка получения профиля Google: {str(e)}")

    if not google_id or not email:
        raise HTTPException(status_code=400, detail="Не удалось получить обязательные данные от Google")

    # 3. Поиск или создание пользователя
    user = db.query(User).filter(User.google_id == google_id).first()
    if not user:
        # Если email уже зарегистрирован с паролем — привязываем Google к нему,
        # а не создаём дубликат (иначе упирались бы в unique email).
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.google_id = google_id
            db.commit()
    if not user:
        user = User(
            email=email,
            google_id=google_id,
            first_name=first_name or "Репетитор",
            last_name=last_name or "",
            is_organizer=False,  # по умолчанию; можно позже изменить
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        # Обновляем имя/фамилию, если они изменились в Google
        if first_name and user.first_name != first_name:
            user.first_name = first_name
        if last_name and user.last_name != last_name:
            user.last_name = last_name
        db.commit()

    # 4. Сохраняем токены Google (зашифрованно)
    save_google_tokens(user, credentials, db)

    # 5. Генерируем наш JWT
    token = create_access_token(str(user.id))

    # 6. Перенаправляем на фронтенд
    frontend_url = f"{PUBLIC_BASE_URL}/auth/google/callback"
    redirect_url = f"{frontend_url}?token={token}"
    redirect = RedirectResponse(url=redirect_url)
    _set_auth_cookie(redirect, token)
    return redirect