"""
Роутер /users — управление пользователями системы.
Доступ: только admin (по брифу).
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.auth import User, Role
from app.auth.dependencies import require_admin
from app.auth.security import hash_password
from app.schemas.auth import UserCreate, UserUpdate, UserRead, RoleRead
from app.schemas.base import PaginatedResponse, MessageResponse


router = APIRouter(
    prefix="/users",
    tags=["users"],
    dependencies=[Depends(require_admin)],
)


# =========================================================================
# Roles helper endpoint (нужен админу в формах)
# =========================================================================

@router.get("/roles/list", response_model=list[RoleRead], summary="Список ролей")
def list_roles(db: Session = Depends(get_db)):
    """Список всех ролей системы."""
    return db.query(Role).order_by(Role.role_id).all()


# =========================================================================
# CRUD пользователей
# =========================================================================

@router.get(
    "/",
    response_model=PaginatedResponse[UserRead],
    summary="Список пользователей",
)
def list_users(
    page: int = 1,
    page_size: int = 50,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Постраничный список с поиском по username/full_name."""
    q = db.query(User).options(joinedload(User.role))
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((User.username.ilike(like)) | (User.full_name.ilike(like)))
    total = q.count()
    items = q.order_by(User.user_id).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse[UserRead](
        items=[UserRead.model_validate(u) for u in items],
        total=total, page=page, page_size=page_size,
    )


@router.get("/{user_id}", response_model=UserRead, summary="Получить пользователя")
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).options(joinedload(User.role)).get(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return UserRead.model_validate(user)


@router.post(
    "/",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать пользователя",
)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    """Создание учётной записи. Пароль автоматически хешируется bcrypt'ом."""
    # Проверка роли
    role = db.get(Role, payload.role_id)
    if role is None:
        raise HTTPException(status_code=422, detail=f"Роль role_id={payload.role_id} не найдена")

    # Создание
    new_user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        email=payload.email,
        role_id=payload.role_id,
        employee_id=payload.employee_id,
        is_active=payload.is_active,
    )
    db.add(new_user)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=f"Конфликт уникальности (username или email уже заняты)",
        )
    db.refresh(new_user)
    # Подгружаем роль
    db.refresh(new_user, attribute_names=["role"])
    return UserRead.model_validate(new_user)


@router.patch("/{user_id}", response_model=UserRead, summary="Обновить пользователя")
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    patch = payload.model_dump(exclude_unset=True)
    if "password" in patch:
        user.password_hash = hash_password(patch.pop("password"))
    if "role_id" in patch:
        role = db.get(Role, patch["role_id"])
        if role is None:
            raise HTTPException(status_code=422, detail=f"Роль role_id={patch['role_id']} не найдена")
    for k, v in patch.items():
        setattr(user, k, v)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Конфликт уникальности")
    db.refresh(user, attribute_names=["role"])
    return UserRead.model_validate(user)


@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    summary="Удалить пользователя",
)
def delete_user(user_id: int, db: Session = Depends(get_db),
                current_user: User = Depends(require_admin)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    if user.user_id == current_user.user_id:
        raise HTTPException(
            status_code=409,
            detail="Нельзя удалить собственную учётную запись",
        )
    db.delete(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="На пользователя ссылаются другие записи (сессии, логи и т.п.)",
        )
    return MessageResponse(message="Пользователь удалён")
