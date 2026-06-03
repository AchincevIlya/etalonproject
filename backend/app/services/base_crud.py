"""
Generic CRUD-сервис для уменьшения копипасты в роутерах справочников.

Поддерживает:
- list(skip, limit, search) - постраничный список с опциональным поиском
- get(id) - получить запись
- create(data) - создать
- update(id, data) - частичное обновление
- delete(id) - удалить
"""
from typing import Any, Generic, List, Optional, Sequence, Type, TypeVar

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import or_, func, Select, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import Base


ModelType = TypeVar("ModelType", bound=Base)
CreateSchema = TypeVar("CreateSchema", bound=BaseModel)
UpdateSchema = TypeVar("UpdateSchema", bound=BaseModel)


class CRUDService(Generic[ModelType, CreateSchema, UpdateSchema]):
    """Generic CRUD-сервис для SQLAlchemy моделей."""

    def __init__(
        self,
        model: Type[ModelType],
        *,
        pk_attr: str,
        search_fields: Sequence[str] = (),
        default_order_by: Optional[str] = None,
    ):
        """
        Args:
            model: SQLAlchemy-модель
            pk_attr: имя поля первичного ключа (например, "customer_id")
            search_fields: поля для текстового поиска через ILIKE
            default_order_by: поле для сортировки по умолчанию
        """
        self.model = model
        self.pk_attr = pk_attr
        self.search_fields = list(search_fields)
        self.default_order_by = default_order_by or pk_attr

    # ----- Чтение -------------------------------------------------------

    def get_or_404(self, db: Session, item_id: int) -> ModelType:
        """Получить запись или вернуть 404."""
        obj = db.get(self.model, item_id)
        if obj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{self.model.__name__} с id={item_id} не найден",
            )
        return obj

    def _apply_search(self, stmt: Select, search: Optional[str]) -> Select:
        """Применить поиск ILIKE по search_fields."""
        if not search or not self.search_fields:
            return stmt
        like = f"%{search.strip()}%"
        conds = [getattr(self.model, f).ilike(like) for f in self.search_fields]
        return stmt.where(or_(*conds))

    def list(
        self,
        db: Session,
        *,
        page: int = 1,
        page_size: int = 50,
        search: Optional[str] = None,
    ) -> tuple[List[ModelType], int]:
        """Постраничный список + total."""
        # Сначала считаем total с теми же фильтрами
        count_stmt = select(func.count()).select_from(self.model)
        count_stmt = self._apply_search(count_stmt, search)
        total = db.execute(count_stmt).scalar_one()

        # Затем сами строки
        stmt = select(self.model)
        stmt = self._apply_search(stmt, search)
        order_col = getattr(self.model, self.default_order_by)
        stmt = stmt.order_by(order_col)
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        items = db.execute(stmt).scalars().all()
        return list(items), total

    # ----- Запись -------------------------------------------------------

    def create(self, db: Session, data: CreateSchema, **extra: Any) -> ModelType:
        """Создать запись. extra - дополнительные поля (например, created_by_id)."""
        payload = data.model_dump(exclude_unset=True)
        payload.update(extra)
        obj = self.model(**payload)
        db.add(obj)
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Нарушение целостности БД: {self._extract_pg_message(e)}",
            )
        db.refresh(obj)
        return obj

    def update(self, db: Session, item_id: int, data: UpdateSchema) -> ModelType:
        """Частичное обновление - только переданные поля."""
        obj = self.get_or_404(db, item_id)
        patch = data.model_dump(exclude_unset=True)
        for k, v in patch.items():
            setattr(obj, k, v)
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Нарушение целостности БД: {self._extract_pg_message(e)}",
            )
        db.refresh(obj)
        return obj

    def delete(self, db: Session, item_id: int) -> None:
        """Удалить запись."""
        obj = self.get_or_404(db, item_id)
        db.delete(obj)
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Невозможно удалить запись: на неё ссылаются другие данные. "
                    f"{self._extract_pg_message(e)}"
                ),
            )

    @staticmethod
    def _extract_pg_message(exc: IntegrityError) -> str:
        """Достать читабельное сообщение из PostgreSQL-ошибки."""
        msg = str(exc.orig) if getattr(exc, "orig", None) else str(exc)
        # Обрезаем длинные служебные стектрейсы
        return msg.splitlines()[0][:300]


__all__ = ["CRUDService"]
