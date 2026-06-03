"""initial schema (30 tables per VKR sections 3.3.5)

Revision ID: 0001_initial
Revises: 
Create Date: 2025-01-01 00:00:00.000000

Создаёт полную схему БД подсистемы управления проектированием:
- 4 служебные таблицы (roles, users, sessions, auth_logs)
- 10 справочных таблиц (3.3.5)
- 1 центральная (projects, 3.3.5)
- 4 таблицы комплекса задач (3.2.1-3.2.4)
- 11 таблиц входной информации (3.3.5)

Используется Base.metadata.create_all() — initial-миграция,
последующие миграции пишутся через op.* в обычном порядке.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa  # noqa: F401

# Импортируем metadata через app.models, чтобы зарегистрировать все ORM-классы
from app.core.database import Base
import app.models  # noqa: F401


# revision identifiers, used by Alembic.
revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Создание всех таблиц из Base.metadata."""
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    """Удаление всех таблиц из Base.metadata."""
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
