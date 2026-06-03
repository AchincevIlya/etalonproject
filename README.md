# Подсистема управления проектированием АСУ ООО «ЭталонПроект»

Демонстрационная информационная система для отдела главных инженеров проекта
(ВКР Ачинцева). Автоматизирует комплекс из 4 задач (разделы 3.2–3.3 ВКР):

| Задача ВКР | Что делает система | Выходная форма |
|---|---|---|
| **3.2.1** Формирование технического задания | CRUD ТЗ, поля по таблице 3.3.6.1 | **Г.1** |
| **3.2.2** Формирование календарного плана | CRUD строк, автоматический расчёт длительности, **PuLP-решатель** (мат. модель) | **Г.2** |
| **3.2.3** Ведение ведомости проектных решений | CRUD + согласование (руководитель проекта) | **Г.3** |
| **3.2.4** Формирование сводной ведомости устранения замечаний | Перенос из 3 таблиц-источников, закрытие замечаний | **Г.4** |

Логическая цепочка задач:

```
Техническое задание → Календарный план → Ведомость проектных решений → Сводная ведомость замечаний
```

## Технологический стек

| Слой | Технологии |
|---|---|
| Backend | Python 3.11, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 |
| Решатель оптимизации | **PuLP** (мат. модель 3.2.2 ВКР) |
| Печать PDF | **WeasyPrint** + Jinja2 (выходные формы Г.1–Г.4) |
| Аутентификация | JWT (HS256) + bcrypt + отзыв сессий |
| Frontend | React 18, TypeScript, Vite, TailwindCSS, axios, react-router |
| База данных | PostgreSQL 16 |
| Администрирование БД | pgAdmin 4 |
| Контейнеризация | Docker, docker-compose |

## Быстрый запуск (3 команды)

**Требования:** установленный Docker Desktop (или Docker Engine + docker-compose v2).

```bash
cd etalonproject
cp .env.example .env
docker compose up -d --build
```

Первый запуск занимает 3–7 минут (сборка контейнеров).

После запуска:

| Сервис | URL | Назначение |
|---|---|---|
| Frontend | http://localhost:5173 | Веб-интерфейс системы |
| Backend Swagger | http://localhost:8000/docs | Документация REST API |
| pgAdmin | http://localhost:5050 | Управление БД |

**Учётные данные pgAdmin** (берутся из `.env`):

- email: `admin@etalon.local`
- пароль: `admin`

Для подключения к БД в pgAdmin:

- Host: `postgres` (имя сервиса в Docker)
- Port: `5432`
- Database: `etalon_db`
- User: `etalon`
- Password: `etalon`

## Тестовые учётные записи

Создаются автоматически скриптом `seed.py` при первом запуске:

| Логин | Пароль | Роль | Полное имя |
|---|---|---|---|
| `admin` | `admin123` | Администратор | Администратор Системы |
| `gip` | `gip123` | Сотрудник отдела ГИП | Семёнова Анна Викторовна |
| `lead` | `lead123` | Руководитель проекта | Григорьев Олег Петрович |

**Распределение прав** (по брифу):

| Действие | admin | gip_employee | project_lead |
|---|:---:|:---:|:---:|
| Просмотр всего | ✓ | ✓ | ✓ |
| Создание/редактирование документов | ✓ | ✓ | — |
| Согласование (статусы документов) | ✓ | — | ✓ |
| Смена статуса проекта | ✓ | — | ✓ |
| Управление пользователями | ✓ | — | — |
| Журнал входов | ✓ | — | — |

## Демонстрационные данные

`seed.py` идемпотентен (повторный запуск не дублирует записи) и наполняет БД:

- 3 заказчика (АО «Стройинвест-Девелопмент», ООО «ГрадЪ-Строй» и др.)
- 5 подразделений, 8 сотрудников
- 9 проектных разделов: `ПЗ, ПЗУ, АР, КР, ИОС1, ИОС2, ИОС3, ПОС, ООС` (по 87-ПП)
- 8 зависимостей между разделами (для PuLP-решателя)
- 5 нормативных документов (СП, ГОСТ Р, Постановление 87)
- **3 демонстрационных проекта:**
  - Многоквартирный жилой дом по ул. Парковая, 15 — полный календарный план с датами
  - Административно-офисное здание «Деловой центр»
  - Реконструкция школы № 42 — план без дат (для демонстрации PuLP-оптимизации «с нуля»)
- ТЗ, ведомости проектных решений, замечания из 3 источников

## Структура проекта

```
etalonproject/
├── docker-compose.yml          # 4 сервиса: postgres, pgadmin, backend, frontend
├── .env.example                # шаблон переменных окружения
├── README.md                   # этот файл
│
├── backend/                    # FastAPI приложение
│   ├── Dockerfile              # Python 3.11 + WeasyPrint deps
│   ├── requirements.txt        # SQLAlchemy, Alembic, Pydantic, PuLP, WeasyPrint, JWT
│   ├── alembic.ini             # конфигурация миграций
│   ├── seed.py                 # наполнение демо-данными
│   │
│   ├── alembic/                # Alembic миграции
│   │   ├── env.py
│   │   └── versions/
│   │       └── 0001_initial.py # создание 30 таблиц БД
│   │
│   ├── templates/print/        # Jinja2 шаблоны для PDF
│   │   ├── base.html
│   │   ├── technical_task.html # Г.1 — ТЗ
│   │   ├── schedule.html       # Г.2 — Календарный план
│   │   ├── decision.html       # Г.3 — Ведомость проектных решений
│   │   └── comment.html        # Г.4 — Сводная ведомость замечаний
│   │
│   └── app/
│       ├── main.py             # точка входа FastAPI, CORS, регистрация роутеров
│       │
│       ├── core/               # конфигурация
│       │   ├── config.py       # Pydantic Settings (.env)
│       │   └── database.py     # SQLAlchemy engine + get_db()
│       │
│       ├── models/             # 30 SQLAlchemy моделей (раздел 3.3.5 ВКР)
│       │   ├── auth.py         # roles, users, sessions, auth_logs
│       │   ├── dictionaries.py # 10 справочников
│       │   ├── projects.py     # projects (центральная таблица)
│       │   ├── technical_tasks.py
│       │   ├── schedules.py
│       │   ├── decisions.py
│       │   ├── comments.py
│       │   └── input_data.py   # 11 таблиц входной информации
│       │
│       ├── schemas/            # Pydantic v2 схемы (DTO)
│       │   ├── base.py
│       │   ├── auth.py
│       │   ├── dictionaries.py
│       │   ├── projects.py
│       │   ├── technical_tasks.py  # + TechnicalTaskPrintForm (Г.1)
│       │   ├── schedules.py        # + ScheduleOptimizeRequest/Response (PuLP)
│       │   ├── decisions.py        # + DecisionPrintForm (Г.3)
│       │   ├── comments.py         # + TransferCommentsRequest/Response
│       │   └── input_data.py
│       │
│       ├── auth/               # JWT + RBAC
│       │   ├── security.py     # bcrypt, JWT encode/decode
│       │   └── dependencies.py # get_current_user, require_roles
│       │
│       ├── routers/            # FastAPI роутеры (154 endpoint-а)
│       │   ├── auth.py             # /auth/login, /me, /logout, /logs
│       │   ├── users.py            # /users (admin)
│       │   ├── dictionaries.py     # 10 справочников
│       │   ├── projects.py         # /projects + смена статуса
│       │   ├── technical_tasks.py  # 3.2.1 + Г.1
│       │   ├── schedules.py        # 3.2.2 + PuLP + Г.2
│       │   ├── decisions.py        # 3.2.3 + согласование + Г.3
│       │   ├── comments.py         # 3.2.4 + перенос + Г.4
│       │   └── input_data.py       # 11 таблиц входной информации
│       │
│       ├── services/           # бизнес-логика
│       │   ├── auth_log_service.py    # запись в auth_logs
│       │   ├── base_crud.py           # generic CRUD
│       │   ├── project_service.py     # заголовок для печатных форм
│       │   ├── schedule_optimizer.py  # PuLP-решатель мат. модели 3.2.2
│       │   ├── comment_service.py     # перенос из 3 источников
│       │   └── print_service.py       # Jinja2 + WeasyPrint
│       │
│       └── utils/
│           └── pdf_response.py # RFC 6266 Content-Disposition (UTF-8)
│
└── frontend/                   # React + TypeScript + Vite + Tailwind
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts
    ├── tailwind.config.js      # корпоративная палитра (без ярких цветов)
    ├── tsconfig.json
    ├── index.html
    │
    └── src/
        ├── main.tsx            # точка входа + AuthProvider
        ├── App.tsx             # роутинг + RequireAuth/RequireRole
        ├── index.css           # Tailwind + строгие корпоративные стили
        │
        ├── api/
        │   ├── client.ts       # axios + JWT-интерсептор
        │   └── index.ts        # все API-методы + downloadPdf()
        │
        ├── types/index.ts      # TypeScript-зеркало Pydantic-схем
        │
        ├── hooks/
        │   ├── useAuth.tsx     # контекст аутентификации + RBAC
        │   └── usePaginatedList.ts
        │
        ├── components/
        │   ├── Form.tsx        # Button, Input, Select, Textarea
        │   └── UI.tsx          # Modal, StatusBadge, Pagination и т.д.
        │
        ├── layouts/
        │   └── AppLayout.tsx   # sidebar + header + workspace
        │
        ├── pages/              # 10 страниц
        │   ├── LoginPage.tsx
        │   ├── DashboardPage.tsx        # счётчики + последние проекты
        │   ├── ProjectsPage.tsx         # CRUD проектов + смена статуса
        │   ├── TechnicalTasksPage.tsx   # 3.2.1 + Г.1 (HTML + PDF)
        │   ├── SchedulesPage.tsx        # 3.2.2 + диалог PuLP + Г.2
        │   ├── DecisionsPage.tsx        # 3.2.3 + согласование + Г.3
        │   ├── CommentsPage.tsx         # 3.2.4 + перенос + Г.4
        │   ├── EmployeesPage.tsx
        │   ├── DictionariesPage.tsx     # 9 справочников через единый рендер
        │   └── AdministrationPage.tsx   # пользователи + журнал входов
        │
        └── utils/format.ts     # форматирование дат, локализация статусов
```

## Команды управления

Все команды выполняются из корня проекта.

### Запуск / остановка

```bash
docker compose up -d --build    # первый запуск (сборка)
docker compose up -d            # последующие запуски
docker compose down             # остановка
docker compose down -v          # остановка + удаление БД (полный сброс)
```

### Просмотр логов

```bash
docker compose logs -f backend       # логи backend
docker compose logs -f frontend      # логи frontend
docker compose logs -f postgres      # логи БД
```

### Миграции (выполняются автоматически при старте backend)

```bash
docker compose exec backend alembic upgrade head      # применить миграции
docker compose exec backend alembic downgrade -1      # откатить одну миграцию
docker compose exec backend alembic current           # текущая версия БД
docker compose exec backend alembic history           # история миграций
```

### Повторное наполнение демо-данными

```bash
docker compose exec backend python seed.py
```

(идемпотентно: повторный запуск не создаёт дубликатов)

### Полный сброс БД и повторное наполнение

```bash
docker compose down -v
docker compose up -d --build
```

## Запуск без Docker (локальная разработка)

### PostgreSQL

Установите PostgreSQL 16 и создайте БД:

```bash
psql -U postgres -c "CREATE USER etalon WITH PASSWORD 'etalon';"
psql -U postgres -c "CREATE DATABASE etalon_db OWNER etalon;"
```

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate                   # Linux/macOS
# .venv\Scripts\activate                    # Windows
pip install -r requirements.txt

cp .env.example .env
# в .env проверьте DATABASE_URL

alembic upgrade head
python seed.py

uvicorn app.main:app --reload --port 8000
```

Откройте http://localhost:8000/docs

### Frontend

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Откройте http://localhost:5173

### Системные библиотеки для WeasyPrint

Локально для PDF потребуются Pango/Cairo (под Ubuntu):

```bash
sudo apt-get install -y libpango-1.0-0 libpangoft2-1.0-0 libcairo2 \
                        libgdk-pixbuf-2.0-0 libffi-dev shared-mime-info \
                        fonts-dejavu fonts-liberation
```

В Docker они уже установлены автоматически.

## Реализованные функции по разделам ВКР

### Раздел 3.2.1 — Техническое задание на проектирование

- Создание/редактирование/удаление ТЗ
- Поля строго по таблице 3.3.6.1: `project_name`, `customer_name`,
  `design_deadline`, `object_parameters`, `engineering_requirements`,
  `special_conditions`
- Печать выходной формы **Г.1** (HTML + PDF через WeasyPrint)

### Раздел 3.2.2 — Календарный план проектных работ

- Создание/редактирование/удаление строк календарного плана
- **Автоматический расчёт длительности** `end_date − start_date`
- Поля по таблице 3.3.6.2: проектный раздел, исполнитель, даты,
  длительность, статус выполнения
- **PuLP-решатель оптимизации** по мат. модели 3.2.2:
  - целевая функция `Z = α·T + β·Σzᵢ + γ·Σwᵢzᵢ + δ·Z_F → min`
  - переменные: `startᵢ`, `endᵢ`, `zᵢ` (просрочка), `T`
  - ограничения: `endᵢ = startᵢ + dᵢ`, зависимости `endⱼ ≤ startᵢ`,
    доступность исполнителей `startᵢ ≥ aᵢ`
  - режимы: dry-run / apply (сохранение в БД)
  - настраиваемые веса α, β, γ, δ
- Печать выходной формы **Г.2** (HTML + PDF)

### Раздел 3.2.3 — Ведомость проектных решений

- CRUD проектных решений
- **Согласование** (доступ только руководителю проекта или admin):
  установка `approval_status`, `approval_date`, примечания
- Поля по таблице 3.3.6.3
- Печать выходной формы **Г.3** (HTML + PDF)

### Раздел 3.2.4 — Сводная ведомость устранения замечаний

- **Перенос замечаний из 3 таблиц-источников** в `project_comments`:
  - `document_check_results` (внутренняя проверка) → `internal_check`
  - `customer_comments` (заказчик) → `customer`
  - `expert_comments` (экспертиза) → `expert`
- Идемпотентность переноса (флаг `is_transferred_to_summary`)
- **Закрытие замечания** (установка `close_date` и статуса «Устранено»)
- Поля по таблице 3.3.6.4
- Печать выходной формы **Г.4** (HTML + PDF)

### Раздел 3.3.5 — Информационное обеспечение

Создано **30 таблиц** базы данных строго по составу из раздела:

- 4 служебные таблицы: `roles`, `users`, `sessions`, `auth_logs`
- 1 центральная: `projects`
- 4 основные задачи: `technical_tasks`, `project_schedules`,
  `project_decisions`, `project_comments`
- 10 справочников: `customers`, `departments`, `employees`,
  `project_sections`, `section_dependencies`, `document_statuses`,
  `comment_statuses`, `normative_documents`, `work_types`, `work_statuses`
- 11 таблиц входной информации: `customer_requirements`,
  `urban_development_plans`, `technical_conditions`, `architectural_concepts`,
  `object_initial_data`, `project_deadlines`, `employee_workloads`,
  `normative_work_durations`, `document_check_results`, `customer_comments`,
  `expert_comments`

### Раздел 3.3.7 — Алгоритмы формирования выходных форм

SQL-запросы из раздела 3.3.7 реализованы в эндпойнтах `/print-form`
через SQLAlchemy JOIN'ы. Поля выходных документов соответствуют
таблицам 3.3.6.1–3.3.6.4.

## API endpoints

Полный список (154 endpoint-а) доступен в Swagger: **http://localhost:8000/docs**

Основные группы:

```
/auth/            login, logout, me, logs
/users/           CRUD пользователей (admin)
/projects/        CRUD проектов + смена статуса
/technical-tasks/ CRUD ТЗ + /{id}/print-form + /{id}/print-pdf
/schedules/       CRUD строк + /optimize (PuLP) + /project/{id}/print-pdf
/decisions/       CRUD + /{id}/approve + /project/{id}/print-pdf
/comments/        CRUD + /transfer + /{id}/close + /project/{id}/print-pdf
+ 10 справочников и 11 таблиц входной информации
```

## Решение проблем

**Backend не стартует, ошибка подключения к БД:**

```bash
docker compose logs postgres   # проверьте healthcheck
docker compose restart backend
```

**PDF не открывается / некорректный:**

Убедитесь, что в `requirements.txt` зафиксирована версия `pydyf==0.10.0`
(совместимость с WeasyPrint 62.3). В свежесобранном образе это уже сделано.

**Порт 5432/5173/8000/5050 уже занят:**

Измените порты в `.env`:

```bash
POSTGRES_PORT=5433
BACKEND_PORT=8001
FRONTEND_PORT=5174
PGADMIN_PORT=5051
```

## Лицензия и авторство

Демонстрационная информационная система для ВКР.
Все терминология и состав задач строго соответствуют тексту дипломной работы
(разделы 3.2–3.3, приложение Г).
