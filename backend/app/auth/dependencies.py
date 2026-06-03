"""
FastAPI-зависимости для аутентификации и авторизации.

Используют:
- HTTP Bearer-токены (Authorization: Bearer <jwt>)
- проверку отзыва токена через таблицу sessions (revoked=True)
- ролевую модель из брифа: admin / gip_employee / project_lead
"""
from typing import Iterable, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.auth import User, UserSession
from app.auth.security import decode_access_token, JWTError


# Класс из FastAPI, рисует кнопку "Authorize" в Swagger
_bearer_scheme = HTTPBearer(auto_error=False)


# --- Текущий пользователь ------------------------------------------------

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Извлекает текущего пользователя по JWT в заголовке Authorization.

    Возможные исключения:
        401 — токен отсутствует / невалиден / истёк / отозван
        403 — пользователь деактивирован
        404 — пользователь не найден (но токен валиден)
    """
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не авторизован",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or not credentials.credentials:
        raise unauthorized

    token = credentials.credentials

    # Декодируем
    try:
        payload = decode_access_token(token)
    except JWTError:
        raise unauthorized

    user_id_str = payload.get("sub")
    jti = payload.get("jti")
    if not user_id_str or not jti:
        raise unauthorized
    try:
        user_id = int(user_id_str)
    except (TypeError, ValueError):
        raise unauthorized

    # Проверяем что сессия с этим JTI существует и не отозвана
    session = (
        db.query(UserSession)
        .filter(UserSession.token_jti == jti)
        .one_or_none()
    )
    if session is None or session.revoked:
        raise unauthorized

    # Грузим пользователя
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Учётная запись деактивирована",
        )

    # Прикрепляем jti к объекту user, чтобы logout мог отозвать сессию
    user.__dict__["_active_jti"] = jti
    return user


def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Версия get_current_user, которая возвращает None вместо 401."""
    if credentials is None or not credentials.credentials:
        return None
    try:
        return get_current_user(credentials=credentials, db=db)
    except HTTPException:
        return None


# --- RBAC ----------------------------------------------------------------

# Роли из брифа
ROLE_ADMIN = "admin"
ROLE_GIP_EMPLOYEE = "gip_employee"
ROLE_PROJECT_LEAD = "project_lead"

ALL_ROLES = (ROLE_ADMIN, ROLE_GIP_EMPLOYEE, ROLE_PROJECT_LEAD)


def require_roles(*allowed_roles: str):
    """
    Фабрика зависимостей: возвращает FastAPI-зависимость, разрешающую доступ
    только пользователям с одной из ролей из allowed_roles.

    Использование:
        @router.post("/projects/", dependencies=[Depends(require_roles("admin", "gip_employee"))])
        def create_project(...): ...
    """
    allowed = set(allowed_roles)

    def _check_roles(user: User = Depends(get_current_user)) -> User:
        # У админа НЕТ автодоступа везде - админ работает только со справочниками,
        # сотрудниками и пользователями. Документы проектов ему недоступны.
        role_code = user.role.role_code if user.role else None
        if role_code not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Требуется одна из ролей: {', '.join(sorted(allowed))}",
            )
        return user

    return _check_roles


# Готовые шорткаты для частых случаев
def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.role or user.role.role_code != ROLE_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Требуется роль администратора",
        )
    return user


def require_gip_or_admin(user: User = Depends(get_current_user)) -> User:
    """
    Создание/редактирование документов проекта.
    Доступно ТОЛЬКО сотруднику отдела ГИП (admin не работает с документами).
    Название сохранено для обратной совместимости в роутерах.
    """
    role_code = user.role.role_code if user.role else None
    if role_code != ROLE_GIP_EMPLOYEE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Требуется роль сотрудника отдела ГИП",
        )
    return user


def require_lead_or_admin(user: User = Depends(get_current_user)) -> User:
    """
    Согласование решений, смена статусов проекта.
    Доступно ТОЛЬКО руководителю проекта (admin не работает с документами).
    Название сохранено для обратной совместимости.
    """
    role_code = user.role.role_code if user.role else None
    if role_code != ROLE_PROJECT_LEAD:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Требуется роль руководителя проекта",
        )
    return user


def require_gip_or_lead(user: User = Depends(get_current_user)) -> User:
    """
    Просмотр документов проекта (без admin).
    Используется для чтения списков проектов, ТЗ, КП, решений, замечаний.
    """
    role_code = user.role.role_code if user.role else None
    if role_code not in (ROLE_GIP_EMPLOYEE, ROLE_PROJECT_LEAD):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Документы проекта доступны сотрудникам отдела ГИП и руководителям проектов",
        )
    return user


__all__ = [
    "get_current_user",
    "get_current_user_optional",
    "require_roles",
    "require_admin",
    "require_gip_or_admin",
    "require_lead_or_admin",
    "require_gip_or_lead",
    "ROLE_ADMIN", "ROLE_GIP_EMPLOYEE", "ROLE_PROJECT_LEAD", "ALL_ROLES",
]
