# =============================================================================
# Backend Dockerfile - FastAPI + SQLAlchemy + Alembic + PuLP + WeasyPrint
# =============================================================================
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Системные библиотеки, необходимые для WeasyPrint (Pango, Cairo, GDK-PixBuf)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libcairo2 \
    libgdk-pixbuf-2.0-0 \
    libffi-dev \
    shared-mime-info \
    fonts-dejavu \
    fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

# Делаем стартовый скрипт исполняемым
RUN chmod +x /app/start.sh

EXPOSE 8000

# Старт: миграции -> сид -> uvicorn на $PORT (для облачного деплоя).
CMD ["/app/start.sh"]
