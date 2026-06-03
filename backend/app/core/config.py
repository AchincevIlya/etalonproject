"""
Конфигурация приложения.

Загружает настройки из переменных окружения (или .env при локальном запуске).
Используется Pydantic Settings v2.
"""
from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Все настройки приложения, читаемые из окружения."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- База данных ---
    DATABASE_URL: str = Field(
        default="postgresql+psycopg2://etalon:etalon@localhost:5432/etalon_db",
        description="URL подключения к PostgreSQL",
    )

    # --- JWT ---
    JWT_SECRET: str = Field(default="change_me", description="Секрет для подписи JWT")
    JWT_ALGORITHM: str = Field(default="HS256")
    JWT_EXPIRE_MINUTES: int = Field(default=720)

    # --- CORS ---
    CORS_ORIGINS: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        description="Разрешённые источники для CORS (через запятую)",
    )

    # --- Окружение ---
    APP_ENV: str = Field(default="development")

    @property
    def sqlalchemy_database_url(self) -> str:
        """Нормализуем URL базы под драйвер psycopg2.

        Облачные провайдеры (Render и др.) выдают URL вида
        ``postgres://...`` или ``postgresql://...``. SQLAlchemy с psycopg2
        ожидает префикс ``postgresql+psycopg2://``. Приводим к нему.
        """
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg2://" + url[len("postgresql://"):]
        return url

    @property
    def cors_origins_list(self) -> List[str]:
        """Преобразуем строку CORS_ORIGINS в список.

        Спецзначение "*" означает «разрешить любые источники» — удобно
        для демонстрационного развёртывания, когда домен фронтенда заранее
        неизвестен (например, превью-деплои Vercel).
        """
        raw = self.CORS_ORIGINS.strip()
        if raw == "*":
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Возвращаем синглтон настроек."""
    return Settings()


# Удобный шорткат
settings = get_settings()
