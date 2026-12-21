from cryptography.fernet import Fernet
from app.config import ENCRYPTION_KEY

# Если ключ не задан, генерируем эфемерный — при перезапуске зашифрованные
# токены станут недействительны, но приложение не упадёт на старте.
if ENCRYPTION_KEY:
    fernet = Fernet(ENCRYPTION_KEY.encode())
else:
    fernet = Fernet.generate_key()
    fernet = Fernet(fernet)

def encrypt(data: str) -> str:
    return fernet.encrypt(data.encode()).decode()

def decrypt(token: str) -> str:
    return fernet.decrypt(token.encode()).decode()
