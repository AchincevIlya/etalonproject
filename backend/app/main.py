"""
Главное приложение FastAPI.

Подсистема управления проектированием АСУ ООО «ЭталонПроект».
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings

# Роутеры
from app.routers import auth as auth_router
from app.routers import users as users_router
from app.routers import projects as projects_router
from app.routers import technical_tasks as technical_tasks_router
from app.routers import schedules as schedules_router
from app.routers import decisions as decisions_router
from app.routers import comments as comments_router
from app.routers.dictionaries import all_dictionary_routers
from app.routers.input_data import all_input_data_routers

# Импорт моделей для регистрации в Base.metadata
import app.models  # noqa: F401


app = FastAPI(
    title="АСУ «ЭталонПроект» — Подсистема управления проектированием",
    description=(
        "Подсистема управления проектированием для отдела главных "
        "инженеров проекта. Автоматизирует формирование технических "
        "заданий, календарных планов, ведомостей проектных решений и "
        "сводных ведомостей устранения замечаний."
    ),
    version="1.0.0",
)


# --- CORS -----------------------------------------------------------------
_cors_origins = settings.cors_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    # При allow_origins=["*"] браузеры запрещают credentials, а проект
    # использует JWT в заголовке Authorization (не cookies), поэтому
    # credentials в этом режиме не нужны.
    allow_credentials=(_cors_origins != ["*"]),
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Healthcheck ---------------------------------------------------------
@app.get("/health", tags=["system"])
def healthcheck():
    """Проверка состояния сервиса."""
    return JSONResponse({"status": "ok", "service": "etalon-backend", "version": "1.0.0"})


# --- Регистрация роутеров ------------------------------------------------

# Аутентификация (этап 4)
app.include_router(auth_router.router)

# Управление пользователями (этап 5)
app.include_router(users_router.router)

# Справочники из 3.3.5 (этап 5)
for r in all_dictionary_routers:
    app.include_router(r)

# Центральная сущность - проекты (этап 6)
app.include_router(projects_router.router)

# Комплекс задач 3.2.1 - 3.2.4 (этап 6)
app.include_router(technical_tasks_router.router)   # 3.2.1
app.include_router(schedules_router.router)         # 3.2.2
app.include_router(decisions_router.router)         # 3.2.3
app.include_router(comments_router.router)          # 3.2.4

# Таблицы входной информации из 3.3.5 (этап 6)
for r in all_input_data_routers:
    app.include_router(r)


# Точка входа для прямого запуска (без uvicorn-cli)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
