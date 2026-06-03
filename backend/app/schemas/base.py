"""
Базовые Pydantic v2 схемы.

Содержит:
- ORMModel — базовый класс с from_attributes=True (для работы с SQLAlchemy)
- PaginatedResponse[T] — обёртка для постраничных списков
- Общие enum-ы (статусы, источники замечаний)
"""
from typing import Generic, List, TypeVar
from datetime import datetime  # noqa: F401

from pydantic import BaseModel, ConfigDict


T = TypeVar("T")


class ORMModel(BaseModel):
    """
    Базовая модель для схем, которые читаются из ORM.
    from_attributes=True позволяет конструировать схему напрямую из объекта SQLAlchemy.
    """
    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
    )


class APIModel(BaseModel):
    """
    Базовая модель для входных схем (Create/Update), не читающихся из ORM.
    """
    model_config = ConfigDict(
        str_strip_whitespace=True,
    )


class PaginatedResponse(BaseModel, Generic[T]):
    """Стандартная обёртка для постраничных ответов API."""
    items: List[T]
    total: int
    page: int = 1
    page_size: int = 50


class MessageResponse(BaseModel):
    """Стандартный ответ-сообщение (например, после DELETE)."""
    message: str
    detail: str | None = None
