# app/services/google_auth.py
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from sqlalchemy.orm import Session
from app.models.user import User
from app.utils.encryption import encrypt, decrypt
from app.config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET

def save_google_tokens(user: User, creds: Credentials, db: Session):
    user.access_token = encrypt(creds.token)
    if creds.refresh_token:
        user.refresh_token = encrypt(creds.refresh_token)
    user.token_expiry = creds.expiry
    db.commit()

def get_google_creds(user: User) -> Credentials:
    token = decrypt(user.access_token)
    refresh_token = decrypt(user.refresh_token) if user.refresh_token else None
    creds = Credentials(
        token=token,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET
    )
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        # Обновляем токен в базе (нужна сессия, но для простоты сохраним в user)
        user.access_token = encrypt(creds.token)
        user.token_expiry = creds.expiry
        # здесь нужно было бы закоммитить, но у нас нет db. 
        # Поэтому вызовем сохранение через внешний код или передадим db.
        # Чтобы не усложнять, оставим обновление на вызывающей стороне.
    return creds

def get_google_creds(user: User, db: Session) -> Credentials:
    token = decrypt(user.access_token)
    refresh_token = decrypt(user.refresh_token) if user.refresh_token else None
    creds = Credentials(
        token=token,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET
    )
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        user.access_token = encrypt(creds.token)
        user.token_expiry = creds.expiry
        db.commit()
    return creds