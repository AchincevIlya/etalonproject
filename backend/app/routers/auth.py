"""
Роутер аутентификации /auth.

Эндпойнты:
- POST /auth/login   - авторизация по username+password, возвращает JWT
- POST /auth/logout  - отзыв сессии (revoked=True в таблице sessions)
- GET  /auth/me      - данные текущего пользователя
- GET  /auth/logs    - журнал событий (только admin)
"""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.database import get_db
from app.models.auth import User, UserSession
from app.auth.security import verify_password, create_access_token
from app.auth.dependencies import get_current_user, require_admin
from app.services.auth_log_service import (
    log_event,
    EVENT_LOGIN_SUCCESS,
    EVENT_LOGIN_FAILED,
    EVENT_LOGOUT,
)
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    UserMe,
    UserRead,
    AuthLogRead,
)
from app.schemas.base import MessageResponse, PaginatedResponse


router = APIRouter(prefix="/auth", tags=["auth"])


def _client_info(request: Request) -> tuple[Optional[str], Optional[str]]:
    """Извлекает IP и User-Agent клиента."""
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


# =========================================================================
# POST /auth/login
# =========================================================================

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Авторизация (вход в систему)",
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Авторизация по username + password. При успехе - возвращает JWT."""
    ip, ua = _client_info(request)

    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.username == payload.username)
        .one_or_none()
    )

    # Проверка наличия и активности
    if user is None or not verify_password(payload.password, user.password_hash):
        log_event(
            db,
            event_type=EVENT_LOGIN_FAILED,
            username_attempt=payload.username,
            ip_address=ip,
            user_agent=ua,
            note="Неверный логин или пароль",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        log_event(
            db,
            event_type=EVENT_LOGIN_FAILED,
            user_id=user.user_id,
            username_attempt=payload.username,
            ip_address=ip,
            user_agent=ua,
            note="Учётная запись деактивирована",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Учётная запись деактивирована",
        )

    # Генерируем токен и пишем сессию
    role_code = user.role.role_code if user.role else ""
    token, jti, expires_at = create_access_token(
        user_id=user.user_id, role_code=role_code
    )

    session = UserSession(
        user_id=user.user_id,
        token_jti=jti,
        expires_at=expires_at.replace(tzinfo=None),  # храним naive UTC
        revoked=False,
        ip_address=ip,
        user_agent=ua,
    )
    db.add(session)

    log_event(
        db,
        event_type=EVENT_LOGIN_SUCCESS,
        user_id=user.user_id,
        username_attempt=user.username,
        ip_address=ip,
        user_agent=ua,
    )

    db.commit()
    db.refresh(user)

    # Считаем оставшееся время жизни токена
    now = datetime.now(timezone.utc)
    expires_in = max(0, int((expires_at - now).total_seconds()))

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserRead.model_validate(user),
    )


# =========================================================================
# POST /auth/logout
# =========================================================================

@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Выход (отзыв текущей сессии)",
)
def logout(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Отозвать текущую JWT-сессию по её JTI."""
    ip, ua = _client_info(request)
    jti = current_user.__dict__.get("_active_jti")

    if jti:
        sess = (
            db.query(UserSession)
            .filter(UserSession.token_jti == jti)
            .one_or_none()
        )
        if sess is not None and not sess.revoked:
            sess.revoked = True

    log_event(
        db,
        event_type=EVENT_LOGOUT,
        user_id=current_user.user_id,
        username_attempt=current_user.username,
        ip_address=ip,
        user_agent=ua,
    )
    db.commit()
    return MessageResponse(message="Выход выполнен", detail="Сессия отозвана")


# =========================================================================
# GET /auth/me
# =========================================================================

@router.get(
    "/me",
    response_model=UserMe,
    summary="Текущий пользователь",
)
def me(current_user: User = Depends(get_current_user)):
    """Информация о текущем пользователе (для frontend после логина)."""
    role = current_user.role
    return UserMe(
        user_id=current_user.user_id,
        username=current_user.username,
        full_name=current_user.full_name,
        email=current_user.email,
        role_code=role.role_code if role else "",
        role_name=role.role_name if role else "",
        employee_id=current_user.employee_id,
        is_active=current_user.is_active,
    )


# =========================================================================
# GET /auth/logs (admin only)
# =========================================================================

@router.get(
    "/logs",
    response_model=PaginatedResponse[AuthLogRead],
    summary="Журнал входов (только администратор)",
    dependencies=[Depends(require_admin)],
)
def list_auth_logs(
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
):
    """Постраничный список событий аутентификации."""
    from app.models.auth import AuthLog
    total = db.query(AuthLog).count()
    items = (
        db.query(AuthLog)
        .order_by(AuthLog.event_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse[AuthLogRead](
        items=[AuthLogRead.model_validate(x) for x in items],
        total=total,
        page=page,
        page_size=page_size,
    )
