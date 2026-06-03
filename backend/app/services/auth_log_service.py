"""
Сервис журналирования событий аутентификации.
Пишет в таблицу auth_logs (служебная, разрешено брифом).
"""
from typing import Optional

from sqlalchemy.orm import Session

from app.models.auth import AuthLog


# Допустимые типы событий
EVENT_LOGIN_SUCCESS = "login_success"
EVENT_LOGIN_FAILED = "login_failed"
EVENT_LOGOUT = "logout"


def log_event(
    db: Session,
    *,
    event_type: str,
    user_id: Optional[int] = None,
    username_attempt: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    note: Optional[str] = None,
) -> AuthLog:
    """Записать событие в auth_logs. НЕ коммитит — пусть делает caller."""
    log = AuthLog(
        event_type=event_type,
        user_id=user_id,
        username_attempt=username_attempt,
        ip_address=ip_address,
        user_agent=user_agent,
        note=note,
    )
    db.add(log)
    db.flush()
    return log


__all__ = [
    "log_event",
    "EVENT_LOGIN_SUCCESS", "EVENT_LOGIN_FAILED", "EVENT_LOGOUT",
]
