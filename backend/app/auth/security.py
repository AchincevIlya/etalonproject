"""
Безопасность: хеширование паролей (bcrypt) и работа с JWT.

JWT содержит:
- sub: user_id (str)
- jti: уникальный идентификатор токена (для отзыва через таблицу sessions)
- exp: время истечения
- iat: время выдачи
- role: код роли (admin / gip_employee / project_lead)
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
import uuid

from jose import jwt, JWTError
from passlib.context import CryptContext

from app.core.config import settings


# --- Хеширование паролей --------------------------------------------------
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """Хешировать пароль bcrypt'ом."""
    return _pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверить пароль против сохранённого хеша."""
    try:
        return _pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False


# --- JWT -----------------------------------------------------------------

def create_access_token(
    user_id: int,
    role_code: str,
    expires_minutes: Optional[int] = None,
) -> tuple[str, str, datetime]:
    """
    Создать JWT access-токен.

    Возвращает кортеж:
        (token, jti, expires_at)

    jti используется для записи в таблицу sessions и отзыва.
    """
    now = datetime.now(timezone.utc)
    exp_minutes = expires_minutes or settings.JWT_EXPIRE_MINUTES
    expires_at = now + timedelta(minutes=exp_minutes)
    jti = uuid.uuid4().hex

    payload = {
        "sub": str(user_id),
        "role": role_code,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token, jti, expires_at


def decode_access_token(token: str) -> dict:
    """
    Декодировать и проверить JWT.

    Бросает JWTError при невалидном/просроченном токене.
    Возвращает payload (dict).
    """
    return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])


__all__ = [
    "hash_password", "verify_password",
    "create_access_token", "decode_access_token",
    "JWTError",
]
