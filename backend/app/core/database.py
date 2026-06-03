"""
Инициализация SQLAlchemy.

- engine: подключение к PostgreSQL
- SessionLocal: фабрика сессий
- Base: декларативный базовый класс для моделей
- get_db: FastAPI-зависимость
"""
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session

from app.core.config import settings


# Engine ---------------------------------------------------------------------
# pool_pre_ping — на случай обрывов соединения с БД.
# echo=False — не засоряем логи SQL'ом; включим при отладке через APP_ENV.
engine = create_engine(
    settings.sqlalchemy_database_url,
    pool_pre_ping=True,
    echo=(settings.APP_ENV == "debug"),
    future=True,
)

# Session фабрика ------------------------------------------------------------
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)


# Декларативный Base ---------------------------------------------------------
class Base(DeclarativeBase):
    """Базовый класс для всех ORM-моделей."""
    pass


# Dependency ----------------------------------------------------------------
def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: открывает сессию БД на время запроса."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
