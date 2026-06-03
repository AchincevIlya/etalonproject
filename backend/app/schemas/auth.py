"""
Схемы аутентификации и пользователей.
"""
from datetime import datetime
from typing import Optional

from pydantic import EmailStr, Field

from app.schemas.base import ORMModel, APIModel


# =========================================================================
# Roles
# =========================================================================

class RoleRead(ORMModel):
    role_id: int
    role_code: str
    role_name: str
    description: Optional[str] = None


# =========================================================================
# Users
# =========================================================================

class UserBase(APIModel):
    username: str = Field(min_length=3, max_length=100)
    full_name: str = Field(min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    role_id: int
    employee_id: Optional[int] = None
    is_active: bool = True


class UserCreate(UserBase):
    """Используется администратором при создании учётной записи."""
    password: str = Field(min_length=6, max_length=100)


class UserUpdate(APIModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    role_id: Optional[int] = None
    employee_id: Optional[int] = None
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=6, max_length=100)


class UserRead(ORMModel):
    user_id: int
    username: str
    full_name: str
    email: Optional[str] = None
    role_id: int
    employee_id: Optional[int] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    role: Optional[RoleRead] = None


# =========================================================================
# Auth: login / token / me
# =========================================================================

class LoginRequest(APIModel):
    username: str
    password: str


class TokenResponse(APIModel):
    """Ответ на /auth/login."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # секунд до истечения
    user: UserRead


class UserMe(ORMModel):
    """Информация о текущем пользователе (/auth/me)."""
    user_id: int
    username: str
    full_name: str
    email: Optional[str] = None
    role_code: str       # admin / gip_employee / project_lead
    role_name: str
    employee_id: Optional[int] = None
    is_active: bool


# =========================================================================
# Auth logs
# =========================================================================

class AuthLogRead(ORMModel):
    log_id: int
    user_id: Optional[int] = None
    username_attempt: Optional[str] = None
    event_type: str  # login_success / login_failed / logout
    event_at: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    note: Optional[str] = None
