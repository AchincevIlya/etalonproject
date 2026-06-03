"""
seed.py — наполнение базы данных демонстрационными данными.

Подсистема управления проектированием АСУ ООО «ЭталонПроект».
Все наименования — строго по терминологии ВКР (разделы 3.2–3.3, приложение Г).

Скрипт ИДЕМПОТЕНТЕН: повторный запуск не дублирует данные
(проверка по уникальным полям перед вставкой).

Запуск:
    python seed.py
или внутри Docker — автоматически из docker-compose (команда backend).
"""
from datetime import date, timedelta
import sys

from sqlalchemy.orm import Session

from app.core.database import SessionLocal, engine, Base
import app.models as M
from app.auth.security import hash_password


# =========================================================================
# Вспомогательные функции
# =========================================================================

def _get_or_create(db: Session, model, defaults: dict | None = None, **filters):
    """
    Найти запись по filters или создать новую.
    Возвращает (объект, создан_ли_флаг).
    """
    instance = db.query(model).filter_by(**filters).one_or_none()
    if instance is not None:
        return instance, False
    params = {**filters, **(defaults or {})}
    instance = model(**params)
    db.add(instance)
    db.flush()
    return instance, True


# =========================================================================
# 1. Роли и пользователи
# =========================================================================

def seed_roles_and_users(db: Session) -> dict:
    """Создаёт 3 роли и 3 пользователя (по брифу)."""
    print("  [1/8] Роли и пользователи...")

    admin_role, _ = _get_or_create(
        db, M.Role, role_code="admin",
        defaults={"role_name": "Администратор",
                  "description": "Полный доступ ко всем функциям системы"},
    )
    gip_role, _ = _get_or_create(
        db, M.Role, role_code="gip_employee",
        defaults={"role_name": "Сотрудник отдела ГИП",
                  "description": "Создание и редактирование документов"},
    )
    lead_role, _ = _get_or_create(
        db, M.Role, role_code="project_lead",
        defaults={"role_name": "Руководитель проекта",
                  "description": "Просмотр, согласование, изменение статусов"},
    )

    # Пользователи (пароли простые — демонстрационная система)
    admin_user, _ = _get_or_create(
        db, M.User, username="admin",
        defaults={
            "password_hash": hash_password("admin123"),
            "full_name": "Администратор Системы",
            "email": "admin@etalonproject.ru",
            "role_id": admin_role.role_id,
            "is_active": True,
        },
    )
    gip_user, _ = _get_or_create(
        db, M.User, username="gip",
        defaults={
            "password_hash": hash_password("gip123"),
            "full_name": "Семёнова Анна Викторовна",
            "email": "semenova@etalonproject.ru",
            "role_id": gip_role.role_id,
            "is_active": True,
        },
    )
    lead_user, _ = _get_or_create(
        db, M.User, username="lead",
        defaults={
            "password_hash": hash_password("lead123"),
            "full_name": "Григорьев Олег Петрович",
            "email": "grigoriev@etalonproject.ru",
            "role_id": lead_role.role_id,
            "is_active": True,
        },
    )

    db.commit()
    return {
        "admin_role": admin_role, "gip_role": gip_role, "lead_role": lead_role,
        "admin_user": admin_user, "gip_user": gip_user, "lead_user": lead_user,
    }


# =========================================================================
# 2. Справочники: заказчики, подразделения, сотрудники
# =========================================================================

def seed_organization(db: Session) -> dict:
    """Заказчики, подразделения, сотрудники."""
    print("  [2/8] Заказчики, подразделения, сотрудники...")

    # --- Заказчики ---
    customers = []
    for name, contact, phone, inn in [
        ("АО «Стройинвест-Девелопмент»", "Морозов Д.А.", "+7 495 100-20-30", "7701234567"),
        ("ООО «ГрадЪ-Строй»", "Лебедева Е.С.", "+7 495 200-30-40", "7702345678"),
        ("МУП «Городское строительное управление»", "Зайцев И.И.", "+7 495 300-40-50", "7703456789"),
    ]:
        c, _ = _get_or_create(
            db, M.Customer, customer_name=name,
            defaults={"contact_person": contact, "contact_phone": phone, "inn": inn},
        )
        customers.append(c)

    # --- Подразделения ---
    departments = {}
    for code, name in [
        ("GIP", "Отдел главных инженеров проекта"),
        ("AR", "Архитектурный отдел"),
        ("KR", "Конструкторский отдел"),
        ("OViK", "Отдел отопления, вентиляции и кондиционирования"),
        ("EO", "Электротехнический отдел"),
    ]:
        d, _ = _get_or_create(
            db, M.Department, department_code=code,
            defaults={"department_name": name},
        )
        departments[code] = d

    # --- Сотрудники ---
    # workload — коэффициент загрузки q_k из мат. модели 3.2.2
    employees = {}
    emp_data = [
        ("Семёнова Анна Викторовна", "Главный инженер проекта", "GIP", "ГИП", 1.0),
        ("Григорьев Олег Петрович", "Руководитель проектной группы", "GIP", "Руководитель проекта", 1.0),
        ("Кравцов Михаил Сергеевич", "Главный архитектор проекта", "AR", "Ответственный исполнитель", 1.0),
        ("Тихонова Ольга Дмитриевна", "Инженер-конструктор 1 категории", "KR", "Ответственный исполнитель", 0.75),
        ("Беляев Артём Игоревич", "Инженер-конструктор 2 категории", "KR", "Исполнитель", 1.0),
        ("Новикова Мария Андреевна", "Инженер ОВиК", "OViK", "Ответственный исполнитель", 0.5),
        ("Фролов Денис Александрович", "Инженер-электрик", "EO", "Ответственный исполнитель", 1.0),
        ("Соколова Наталья Юрьевна", "Инженер-проектировщик ВК", "OViK", "Ответственный исполнитель", 0.75),
    ]
    for full_name, position, dept_code, project_role, workload in emp_data:
        e, _ = _get_or_create(
            db, M.Employee, full_name=full_name,
            defaults={
                "position": position,
                "department_id": departments[dept_code].department_id,
                "project_role": project_role,
                "workload": workload,
            },
        )
        employees[full_name] = e

    db.commit()

    # Привязываем учётные записи к сотрудникам
    gip_user = db.query(M.User).filter_by(username="gip").one()
    lead_user = db.query(M.User).filter_by(username="lead").one()
    if gip_user.employee_id is None:
        gip_user.employee_id = employees["Семёнова Анна Викторовна"].employee_id
    if lead_user.employee_id is None:
        lead_user.employee_id = employees["Григорьев Олег Петрович"].employee_id
    db.commit()

    return {"customers": customers, "departments": departments, "employees": employees}


# =========================================================================
# 3. Справочники: разделы, зависимости, статусы, нормативы, типы работ
# =========================================================================

def seed_dictionaries(db: Session) -> dict:
    """Проектные разделы, зависимости, статусы, нормативные документы, типы работ."""
    print("  [3/8] Проектные разделы, статусы, нормативные документы...")

    # --- Проектные разделы (стадия "Проектная документация" по 87-ПП) ---
    # normative_duration_days — нормативная длительность d_i из мат. модели 3.2.2
    sections = {}
    section_data = [
        ("ПЗ", "Пояснительная записка", 10),
        ("ПЗУ", "Схема планировочной организации земельного участка", 15),
        ("АР", "Архитектурные решения", 25),
        ("КР", "Конструктивные и объёмно-планировочные решения", 35),
        ("ИОС1", "Система электроснабжения", 20),
        ("ИОС2", "Система водоснабжения и водоотведения", 20),
        ("ИОС3", "Отопление, вентиляция и кондиционирование", 22),
        ("ПОС", "Проект организации строительства", 15),
        ("ООС", "Перечень мероприятий по охране окружающей среды", 12),
    ]
    for code, name, duration in section_data:
        s, _ = _get_or_create(
            db, M.ProjectSection, section_code=code,
            defaults={"section_name": name, "normative_duration_days": duration},
        )
        sections[code] = s

    db.commit()

    # --- Зависимости между разделами (p_ij из мат. модели 3.2.2) ---
    # Логика: АР зависит от ПЗУ; КР — от АР; инженерные разделы — от АР и КР; ПОС — от КР
    dependency_pairs = [
        ("АР", "ПЗУ"),
        ("КР", "АР"),
        ("ИОС1", "АР"),
        ("ИОС2", "АР"),
        ("ИОС3", "АР"),
        ("ИОС3", "КР"),
        ("ПОС", "КР"),
        ("ПЗ", "КР"),
    ]
    for sec_code, dep_code in dependency_pairs:
        _get_or_create(
            db, M.SectionDependency,
            section_id=sections[sec_code].section_id,
            depends_on_section_id=sections[dep_code].section_id,
        )

    # --- Статусы документов (для согласования — 3.3.6.3) ---
    doc_statuses = {}
    for code, name, order in [
        ("draft", "Черновик", 1),
        ("on_review", "На рассмотрении", 2),
        ("approved", "Согласовано", 3),
        ("rejected", "Отклонено", 4),
        ("revision", "На доработке", 5),
    ]:
        st, _ = _get_or_create(
            db, M.DocumentStatus, status_code=code,
            defaults={"status_name": name, "sort_order": order},
        )
        doc_statuses[code] = st

    # --- Статусы замечаний (3.3.6.4) ---
    comment_statuses = {}
    for code, name, order in [
        ("open", "Открыто", 1),
        ("in_progress", "В работе", 2),
        ("resolved", "Устранено", 3),
        ("rejected", "Отклонено", 4),
    ]:
        st, _ = _get_or_create(
            db, M.CommentStatus, status_code=code,
            defaults={"status_name": name, "sort_order": order},
        )
        comment_statuses[code] = st

    # --- Статусы выполнения работ (3.3.6.2) ---
    work_statuses = {}
    for code, name, order in [
        ("not_started", "Не начато", 1),
        ("in_progress", "Выполняется", 2),
        ("completed", "Выполнено", 3),
        ("suspended", "Приостановлено", 4),
    ]:
        st, _ = _get_or_create(
            db, M.WorkStatus, status_code=code,
            defaults={"status_name": name, "sort_order": order},
        )
        work_statuses[code] = st

    # --- Нормативные документы ---
    for code, name, year in [
        ("СП 48.13330.2019", "Организация строительства", 2019),
        ("СП 20.13330.2016", "Нагрузки и воздействия", 2016),
        ("СП 60.13330.2020", "Отопление, вентиляция и кондиционирование воздуха", 2020),
        ("ГОСТ Р 21.101-2020", "Основные требования к проектной и рабочей документации", 2020),
        ("Постановление 87", "О составе разделов проектной документации", 2008),
    ]:
        _get_or_create(
            db, M.NormativeDocument, norm_code=code,
            defaults={"norm_name": name, "approval_year": year},
        )

    # --- Типы работ ---
    work_types = {}
    for name in [
        "Проектирование", "Согласование", "Экспертиза",
        "Внутренняя проверка", "Корректировка",
    ]:
        wt, _ = _get_or_create(db, M.WorkType, work_type_name=name)
        work_types[name] = wt

    db.commit()
    return {
        "sections": sections,
        "doc_statuses": doc_statuses,
        "comment_statuses": comment_statuses,
        "work_statuses": work_statuses,
        "work_types": work_types,
    }


# =========================================================================
# 4. Проекты
# =========================================================================

def seed_projects(db: Session, org: dict, employees: dict) -> list:
    """Создаёт 6 демонстрационных проектов."""
    print("  [4/8] Проекты...")

    customers = org["customers"]
    emp = employees

    projects_data = [
        {
            "project_name": "Многоквартирный жилой дом по ул. Парковая, 15",
            "object_name": "16-этажный жилой дом на 192 квартиры",
            "customer_id": customers[0].customer_id,
            "design_start_date": date(2025, 2, 1),
            "design_end_date": date(2025, 9, 30),
            "project_status": "in_progress",
            "chief_engineer_id": emp["Семёнова Анна Викторовна"].employee_id,
            "project_manager_id": emp["Григорьев Олег Петрович"].employee_id,
            "description": "Проектная документация стадии «П» для жилого комплекса.",
        },
        {
            "project_name": "Административно-офисное здание «Деловой центр»",
            "object_name": "8-этажное офисное здание класса B+",
            "customer_id": customers[1].customer_id,
            "design_start_date": date(2025, 3, 15),
            "design_end_date": date(2025, 11, 15),
            "project_status": "draft",
            "chief_engineer_id": emp["Семёнова Анна Викторовна"].employee_id,
            "project_manager_id": emp["Григорьев Олег Петрович"].employee_id,
            "description": "Объект коммерческого назначения с подземной автостоянкой.",
        },
        {
            "project_name": "Реконструкция школы № 42",
            "object_name": "Капитальный ремонт и пристройка спортивного блока",
            "customer_id": customers[2].customer_id,
            "design_start_date": date(2025, 1, 20),
            "design_end_date": date(2025, 6, 20),
            "project_status": "on_approval",
            "chief_engineer_id": emp["Семёнова Анна Викторовна"].employee_id,
            "project_manager_id": emp["Григорьев Олег Петрович"].employee_id,
            "description": "Реконструкция объекта образования с надстройкой.",
        },
        {
            "project_name": "Торгово-развлекательный центр «Северный»",
            "object_name": "ТРЦ с многоуровневой автостоянкой и кинотеатром",
            "customer_id": customers[0].customer_id,
            "design_start_date": date(2025, 4, 1),
            "design_end_date": date(2026, 2, 28),
            "project_status": "in_progress",
            "chief_engineer_id": emp["Семёнова Анна Викторовна"].employee_id,
            "project_manager_id": emp["Григорьев Олег Петрович"].employee_id,
            "description": "Объект коммерческого назначения с подземной автостоянкой на 350 машино-мест.",
        },
        {
            "project_name": "Поликлиника на 600 посещений в смену",
            "object_name": "Городская поликлиника, 4-этажное здание с подвалом",
            "customer_id": customers[2].customer_id,
            "design_start_date": date(2025, 2, 15),
            "design_end_date": date(2025, 10, 31),
            "project_status": "in_progress",
            "chief_engineer_id": emp["Семёнова Анна Викторовна"].employee_id,
            "project_manager_id": emp["Григорьев Олег Петрович"].employee_id,
            "description": "Объект здравоохранения, 600 посещений/смена. Сложные требования по системам ОВиК.",
        },
        {
            "project_name": "Производственный корпус машиностроительного завода",
            "object_name": "Одноэтажный производственный корпус с пристройкой АБК",
            "customer_id": customers[1].customer_id,
            "design_start_date": date(2025, 5, 1),
            "design_end_date": date(2026, 1, 31),
            "project_status": "draft",
            "chief_engineer_id": emp["Семёнова Анна Викторовна"].employee_id,
            "project_manager_id": emp["Григорьев Олег Петрович"].employee_id,
            "description": "Промышленный объект с большепролётными конструкциями.",
        },
    ]

    projects = []
    for pdata in projects_data:
        p, _ = _get_or_create(
            db, M.Project, project_name=pdata["project_name"],
            defaults={k: v for k, v in pdata.items() if k != "project_name"},
        )
        projects.append(p)

    db.commit()
    return projects


# =========================================================================
# 5. Технические задания (3.2.1)
# =========================================================================

def seed_technical_tasks(db: Session, projects: list, dicts: dict) -> list:
    """Технические задания на проектирование для каждого проекта."""
    print("  [5/8] Технические задания (3.2.1)...")

    admin_user = db.query(M.User).filter_by(username="admin").one()
    doc_statuses = dicts["doc_statuses"]

    tt_data = [
        {
            "project": projects[0],
            "task_number": "ТЗ-2025-001",
            "task_date": date(2025, 1, 25),
            "design_deadline": date(2025, 9, 30),
            "object_parameters": (
                "Этажность — 16 этажей; количество квартир — 192; "
                "общая площадь здания — 14 200 м²; "
                "высота этажа — 3,0 м; конструктивная схема — монолитный каркас."
            ),
            "engineering_requirements": (
                "Теплоснабжение — от городских сетей; "
                "вентиляция — приточно-вытяжная с механическим побуждением; "
                "электроснабжение — II категория надёжности; "
                "водоснабжение — от городского водопровода."
            ),
            "special_conditions": (
                "Расчётная сейсмичность площадки — 6 баллов. "
                "Грунтовые воды на отметке -3,2 м. "
                "Проектирование с учётом маломобильных групп населения."
            ),
            "status_code": "approved",
        },
        {
            "project": projects[1],
            "task_number": "ТЗ-2025-002",
            "task_date": date(2025, 3, 10),
            "design_deadline": date(2025, 11, 15),
            "object_parameters": (
                "Этажность — 8 этажей + подземная автостоянка; "
                "общая площадь — 9 800 м²; класс энергоэффективности — B+."
            ),
            "engineering_requirements": (
                "Система кондиционирования — центральная; "
                "электроснабжение — I категория надёжности; "
                "слаботочные системы — СКС, СКУД, пожарная сигнализация."
            ),
            "special_conditions": (
                "Размещение в условиях плотной городской застройки. "
                "Ограничение по высоте — 32 м."
            ),
            "status_code": "draft",
        },
        {
            "project": projects[2],
            "task_number": "ТЗ-2025-003",
            "task_date": date(2025, 1, 15),
            "design_deadline": date(2025, 6, 20),
            "object_parameters": (
                "Существующее здание — 3 этажа, 1975 года постройки; "
                "пристройка спортивного блока — 2 этажа, 1 200 м²."
            ),
            "engineering_requirements": (
                "Сохранение существующих инженерных систем с модернизацией; "
                "новый узел отопления для пристройки."
            ),
            "special_conditions": (
                "Производство работ без остановки учебного процесса. "
                "Обследование несущих конструкций перед проектированием."
            ),
            "status_code": "on_review",
        },
        {
            "project": projects[3],
            "task_number": "ТЗ-2025-004",
            "task_date": date(2025, 3, 25),
            "design_deadline": date(2026, 2, 28),
            "object_parameters": (
                "Этажность — 5 надземных + 2 подземных уровня; "
                "общая площадь — 42 500 м²; число посетителей в час пик — 4 800 чел."
            ),
            "engineering_requirements": (
                "Электроснабжение — I категория надёжности с АВР; "
                "система автоматического пожаротушения для всех помещений; "
                "приточно-вытяжная вентиляция с увлажнением и охлаждением."
            ),
            "special_conditions": (
                "Сложные требования к эвакуации. "
                "Пристройка кинотеатра на 6 залов с шумоизоляцией."
            ),
            "status_code": "approved",
        },
        {
            "project": projects[4],
            "task_number": "ТЗ-2025-005",
            "task_date": date(2025, 2, 5),
            "design_deadline": date(2025, 10, 31),
            "object_parameters": (
                "Этажность — 4 этажа + подвал; общая площадь — 6 800 м²; "
                "пропускная способность — 600 посещений в смену."
            ),
            "engineering_requirements": (
                "Медицинский газопровод (кислород, медицинский воздух); "
                "система чистых помещений в операционных; "
                "автономное аварийное электропитание (ДГУ)."
            ),
            "special_conditions": (
                "Требования СанПиН 2.1.3678-20. "
                "Раздельные потоки персонала и пациентов."
            ),
            "status_code": "approved",
        },
        {
            "project": projects[5],
            "task_number": "ТЗ-2025-006",
            "task_date": date(2025, 4, 20),
            "design_deadline": date(2026, 1, 31),
            "object_parameters": (
                "Площадь застройки — 12 400 м²; пролёт — 24 м; "
                "высота до низа ферм — 9,6 м; нагрузка на кран — 16 т."
            ),
            "engineering_requirements": (
                "Принудительная вытяжная вентиляция с местными отсосами; "
                "электроснабжение — II категория; "
                "сжатый воздух от компрессорной станции."
            ),
            "special_conditions": (
                "Большепролётные металлические конструкции. "
                "Производственная категория Г по пожарной опасности."
            ),
            "status_code": "draft",
        },
    ]

    tasks = []
    for d in tt_data:
        t, _ = _get_or_create(
            db, M.TechnicalTask, task_number=d["task_number"],
            defaults={
                "project_id": d["project"].project_id,
                "task_date": d["task_date"],
                "design_deadline": d["design_deadline"],
                "object_parameters": d["object_parameters"],
                "engineering_requirements": d["engineering_requirements"],
                "special_conditions": d["special_conditions"],
                "status_id": doc_statuses[d["status_code"]].status_id,
                "created_by_id": admin_user.user_id,
            },
        )
        tasks.append(t)

    db.commit()
    return tasks


# =========================================================================
# 6. Календарные планы (3.2.2)
# =========================================================================

def seed_schedules(db: Session, projects: list, tasks: list, dicts: dict, employees: dict):
    """Календарные планы проектных работ для проектов."""
    print("  [6/8] Календарные планы (3.2.2)...")

    sections = dicts["sections"]
    work_statuses = dicts["work_statuses"]
    work_types = dicts["work_types"]
    emp = employees

    # Для проекта 1 — детальный календарный план по всем разделам.
    # control_deadline — контрольный срок D_i; priority — приоритет w_i (3.2.2).
    p1 = projects[0]
    tt1 = tasks[0]
    start = date(2025, 2, 1)

    # (раздел, исполнитель, смещение начала в днях, статус, приоритет)
    plan_p1 = [
        ("ПЗУ", "Кравцов Михаил Сергеевич", 0, "completed", 2),
        ("АР", "Кравцов Михаил Сергеевич", 15, "in_progress", 3),
        ("КР", "Тихонова Ольга Дмитриевна", 40, "in_progress", 3),
        ("ИОС1", "Фролов Денис Александрович", 75, "not_started", 2),
        ("ИОС2", "Соколова Наталья Юрьевна", 75, "not_started", 2),
        ("ИОС3", "Новикова Мария Андреевна", 95, "not_started", 2),
        ("ПОС", "Тихонова Ольга Дмитриевна", 115, "not_started", 1),
        ("ПЗ", "Семёнова Анна Викторовна", 130, "not_started", 1),
    ]

    for sec_code, emp_name, offset, status_code, priority in plan_p1:
        section = sections[sec_code]
        duration = section.normative_duration_days or 20
        s_date = start + timedelta(days=offset)
        e_date = s_date + timedelta(days=duration)
        # контрольный срок — на 5 дней позже планового окончания
        control = e_date + timedelta(days=5)

        # idempotent: проверяем по (project, section)
        existing = (
            db.query(M.ProjectSchedule)
            .filter_by(project_id=p1.project_id, section_id=section.section_id)
            .one_or_none()
        )
        if existing is None:
            db.add(M.ProjectSchedule(
                project_id=p1.project_id,
                technical_task_id=tt1.technical_task_id,
                section_id=section.section_id,
                employee_id=emp[emp_name].employee_id,
                work_type_id=work_types["Проектирование"].work_type_id,
                status_id=work_statuses[status_code].status_id,
                start_date=s_date,
                end_date=e_date,
                duration_days=duration,
                control_deadline=control,
                priority=priority,
                delay_days=0,
            ))

    # Для проекта 3 — короткий план (3 раздела), без дат —
    # чтобы продемонстрировать работу PuLP-оптимизатора «с нуля».
    p3 = projects[2]
    tt3 = tasks[2]
    for sec_code, emp_name, priority in [
        ("АР", "Кравцов Михаил Сергеевич", 3),
        ("КР", "Беляев Артём Игоревич", 3),
        ("ИОС3", "Новикова Мария Андреевна", 2),
    ]:
        section = sections[sec_code]
        existing = (
            db.query(M.ProjectSchedule)
            .filter_by(project_id=p3.project_id, section_id=section.section_id)
            .one_or_none()
        )
        if existing is None:
            db.add(M.ProjectSchedule(
                project_id=p3.project_id,
                technical_task_id=tt3.technical_task_id,
                section_id=section.section_id,
                employee_id=emp[emp_name].employee_id,
                work_type_id=work_types["Проектирование"].work_type_id,
                status_id=work_statuses["not_started"].status_id,
                duration_days=section.normative_duration_days,
                priority=priority,
                delay_days=0,
            ))

    db.commit()


# =========================================================================
# 7. Ведомости проектных решений (3.2.3) и сводные ведомости замечаний (3.2.4)
# =========================================================================

def seed_decisions_and_comments(db: Session, projects: list, dicts: dict, employees: dict):
    """Ведомости проектных решений и сводные ведомости замечаний."""
    print("  [7/8] Ведомости проектных решений и замечаний (3.2.3, 3.2.4)...")

    sections = dicts["sections"]
    doc_statuses = dicts["doc_statuses"]
    comment_statuses = dicts["comment_statuses"]
    emp = employees
    p1 = projects[0]

    # --- Ведомость проектных решений (3.2.3) для проекта 1 ---
    decisions_data = [
        ("ПЗУ", "Кравцов Михаил Сергеевич",
         "Принята схема с въездом со стороны ул. Парковая, организовано 96 машино-мест.",
         "approved", date(2025, 2, 20),
         "Соответствует градостроительному плану."),
        ("АР", "Кравцов Михаил Сергеевич",
         "Фасадные решения — навесной вентилируемый фасад с керамогранитом. "
         "Входные группы — с витражным остеклением.",
         "on_review", None,
         "Передано на согласование заказчику."),
        ("КР", "Тихонова Ольга Дмитриевна",
         "Несущий каркас — монолитный железобетон. Фундамент — свайный с ростверком. "
         "Толщина наружных стен — 200 мм.",
         "approved", date(2025, 4, 10),
         None),
        ("ИОС3", "Новикова Мария Андреевна",
         "Система вентиляции — приточно-вытяжная с рекуперацией тепла. "
         "Отопление — двухтрубная горизонтальная система.",
         "draft", None,
         "В разработке."),
    ]

    for sec_code, emp_name, text, status_code, appr_date, notes in decisions_data:
        section = sections[sec_code]
        existing = (
            db.query(M.ProjectDecision)
            .filter_by(project_id=p1.project_id, section_id=section.section_id,
                       decision_text=text)
            .one_or_none()
        )
        if existing is None:
            db.add(M.ProjectDecision(
                project_id=p1.project_id,
                section_id=section.section_id,
                employee_id=emp[emp_name].employee_id,
                approval_status=doc_statuses[status_code].status_id,
                decision_text=text,
                notes=notes,
                approval_date=appr_date,
                meets_requirements=(status_code == "approved"),
            ))

    db.flush()

    # --- Таблицы-источники замечаний (3.2.4) для проекта 1 ---
    # 1) Результаты внутренней проверки
    check_data = [
        ("АР", "Григорьев Олег Петрович",
         "На листе АР-12 не указаны отметки оконных проёмов в осях 5-7."),
        ("КР", "Григорьев Олег Петрович",
         "В спецификации КР-3 расходится количество арматуры с расчётной частью."),
    ]
    for sec_code, inspector_name, text in check_data:
        existing = (
            db.query(M.DocumentCheckResult)
            .filter_by(project_id=p1.project_id, discrepancy_text=text)
            .one_or_none()
        )
        if existing is None:
            db.add(M.DocumentCheckResult(
                project_id=p1.project_id,
                section_id=sections[sec_code].section_id,
                check_date=date(2025, 4, 15),
                inspector_id=emp[inspector_name].employee_id,
                discrepancy_text=text,
                is_transferred_to_summary=False,
            ))

    # 2) Замечания заказчика
    customer_comment_data = [
        ("АР", "Морозов Д.А.",
         "Заказчик просит предусмотреть колясочные на первом этаже каждой секции."),
    ]
    for sec_code, contact, text in customer_comment_data:
        existing = (
            db.query(M.CustomerComment)
            .filter_by(project_id=p1.project_id, comment_text=text)
            .one_or_none()
        )
        if existing is None:
            db.add(M.CustomerComment(
                project_id=p1.project_id,
                section_id=sections[sec_code].section_id,
                comment_text=text,
                received_date=date(2025, 4, 20),
                contact_person=contact,
                is_transferred_to_summary=False,
            ))

    # 3) Замечания экспертизы
    expert_comment_data = [
        ("КР", "ООО «Негосударственная экспертиза»",
         "Необходимо уточнить расчёт на прогрессирующее обрушение.",
         date(2025, 5, 30)),
        ("ИОС3", "ООО «Негосударственная экспертиза»",
         "Расчёт воздухообмена выполнить с учётом п. 7.1.5 СП 60.13330.2020.",
         date(2025, 5, 30)),
    ]
    for sec_code, org_name, text, deadline in expert_comment_data:
        existing = (
            db.query(M.ExpertComment)
            .filter_by(project_id=p1.project_id, comment_text=text)
            .one_or_none()
        )
        if existing is None:
            db.add(M.ExpertComment(
                project_id=p1.project_id,
                section_id=sections[sec_code].section_id,
                comment_text=text,
                received_date=date(2025, 5, 25),
                deadline_date=deadline,
                expert_organization=org_name,
                expertise_number="76-2-1-3-2025",
                is_transferred_to_summary=False,
            ))

    db.commit()

    # --- Перенос замечаний в сводную ведомость (через сервис) ---
    from app.services.comment_service import transfer_comments
    from app.schemas.comments import TransferCommentsRequest

    # Переносим только если сводная ведомость для проекта пуста
    existing_comments = (
        db.query(M.ProjectComment)
        .filter_by(project_id=p1.project_id)
        .count()
    )
    if existing_comments == 0:
        transfer_comments(db, TransferCommentsRequest(project_id=p1.project_id))

        # Часть замечаний пометим как «В работе» / «Устранено» — для наглядности
        comments = (
            db.query(M.ProjectComment)
            .filter_by(project_id=p1.project_id)
            .order_by(M.ProjectComment.comment_id)
            .all()
        )
        if len(comments) >= 1:
            comments[0].status_id = comment_statuses["resolved"].status_id
            comments[0].close_date = date(2025, 4, 25)
            # назначим исполнителя
            comments[0].employee_id = emp["Кравцов Михаил Сергеевич"].employee_id
        if len(comments) >= 2:
            comments[1].status_id = comment_statuses["in_progress"].status_id
            comments[1].employee_id = emp["Тихонова Ольга Дмитриевна"].employee_id
            comments[1].deadline_date = date(2025, 5, 15)
        db.commit()


# =========================================================================
# 8. Прочие таблицы входной информации (3.3.5)
# =========================================================================

def seed_input_data(db: Session, projects: list, dicts: dict, employees: dict):
    """Таблицы входной информации, не задействованные в seed_decisions_and_comments."""
    print("  [8/8] Таблицы входной информации (3.3.5)...")

    sections = dicts["sections"]
    p1, p2, p3 = projects[0], projects[1], projects[2]

    # --- customer_requirements ---
    for proj, text in [
        (p1, "Обеспечить класс энергоэффективности здания не ниже B."),
        (p1, "Предусмотреть видеонаблюдение входных групп и придомовой территории."),
        (p2, "Организовать подземную автостоянку не менее чем на 60 машино-мест."),
    ]:
        existing = db.query(M.CustomerRequirement).filter_by(
            project_id=proj.project_id, requirement_text=text).one_or_none()
        if existing is None:
            db.add(M.CustomerRequirement(
                project_id=proj.project_id,
                requirement_text=text,
                received_date=date(2025, 1, 20),
            ))

    # --- urban_development_plans ---
    for proj, number, area in [
        (p1, "ГПЗУ-77-2024-001234", 5400.0),
        (p2, "ГПЗУ-77-2025-005678", 3200.0),
    ]:
        existing = db.query(M.UrbanDevelopmentPlan).filter_by(
            plan_number=number).one_or_none()
        if existing is None:
            db.add(M.UrbanDevelopmentPlan(
                project_id=proj.project_id,
                plan_number=number,
                issue_date=date(2024, 12, 10),
                land_plot_area=area,
                permitted_use="Многоэтажная жилая застройка",
            ))

    # --- technical_conditions ---
    for proj, net_type, org in [
        (p1, "Электроснабжение", "ПАО «Россети»"),
        (p1, "Водоснабжение", "АО «Водоканал»"),
        (p1, "Теплоснабжение", "ПАО «Теплосеть»"),
        (p2, "Электроснабжение", "ПАО «Россети»"),
    ]:
        existing = db.query(M.TechnicalCondition).filter_by(
            project_id=proj.project_id, network_type=net_type).one_or_none()
        if existing is None:
            db.add(M.TechnicalCondition(
                project_id=proj.project_id,
                network_type=net_type,
                issuing_organization=org,
                issue_date=date(2025, 1, 15),
                valid_until=date(2027, 1, 15),
            ))

    # --- architectural_concepts ---
    existing = db.query(M.ArchitecturalConcept).filter_by(
        project_id=p1.project_id).first()
    if existing is None:
        db.add(M.ArchitecturalConcept(
            project_id=p1.project_id,
            concept_name="Архитектурная концепция ЖК «Парковый»",
            author="Кравцов М.С.",
            approval_date=date(2025, 1, 28),
            description="Современное жилое здание с навесным вентилируемым фасадом.",
        ))

    # --- object_initial_data ---
    for proj, obj_type, area, floors, height in [
        (p1, "Многоквартирный жилой дом", 14200.0, 16, 51.0),
        (p2, "Административно-офисное здание", 9800.0, 8, 32.0),
        (p3, "Объект образования (реконструкция)", 4800.0, 3, 12.0),
    ]:
        existing = db.query(M.ObjectInitialData).filter_by(
            project_id=proj.project_id).first()
        if existing is None:
            db.add(M.ObjectInitialData(
                project_id=proj.project_id,
                object_type=obj_type,
                total_area=area,
                floors=floors,
                height_m=height,
            ))

    # --- project_deadlines ---
    for proj, dtype, ddate in [
        (p1, "Контрактный срок", date(2025, 9, 30)),
        (p1, "Желаемый срок заказчика", date(2025, 9, 15)),
        (p2, "Контрактный срок", date(2025, 11, 15)),
        (p3, "Контрактный срок", date(2025, 6, 20)),
    ]:
        existing = db.query(M.ProjectDeadline).filter_by(
            project_id=proj.project_id, deadline_type=dtype).one_or_none()
        if existing is None:
            db.add(M.ProjectDeadline(
                project_id=proj.project_id,
                deadline_type=dtype,
                deadline_date=ddate,
            ))

    # --- employee_workloads (a_k, q_k из мат. модели 3.2.2) ---
    emp = employees
    workload_data = [
        ("Кравцов Михаил Сергеевич", date(2025, 2, 1), date(2025, 12, 31), 1.0, date(2025, 2, 1)),
        ("Тихонова Ольга Дмитриевна", date(2025, 2, 1), date(2025, 12, 31), 0.75, date(2025, 3, 1)),
        ("Новикова Мария Андреевна", date(2025, 2, 1), date(2025, 12, 31), 0.5, date(2025, 4, 1)),
        ("Фролов Денис Александрович", date(2025, 2, 1), date(2025, 12, 31), 1.0, date(2025, 2, 15)),
    ]
    for emp_name, p_start, p_end, factor, avail in workload_data:
        existing = db.query(M.EmployeeWorkload).filter_by(
            employee_id=emp[emp_name].employee_id, period_start=p_start).one_or_none()
        if existing is None:
            db.add(M.EmployeeWorkload(
                employee_id=emp[emp_name].employee_id,
                period_start=p_start,
                period_end=p_end,
                workload_factor=factor,
                available_from=avail,
            ))

    # --- normative_work_durations (d_i из мат. модели 3.2.2) ---
    norm_durations = [
        ("АР", 25, "Жилое здание"),
        ("КР", 35, "Жилое здание"),
        ("ИОС1", 20, "Жилое здание"),
        ("ИОС2", 20, "Жилое здание"),
        ("ИОС3", 22, "Жилое здание"),
    ]
    for sec_code, duration, obj_type in norm_durations:
        section = sections[sec_code]
        existing = db.query(M.NormativeWorkDuration).filter_by(
            section_id=section.section_id, object_type=obj_type).one_or_none()
        if existing is None:
            db.add(M.NormativeWorkDuration(
                section_id=section.section_id,
                duration_days=duration,
                object_type=obj_type,
            ))

    db.commit()


# =========================================================================
# 9. Доп. наполнение остальных проектов (КП, решения, замечания)
# =========================================================================

def seed_extra_project_data(db: Session, projects: list, tasks: list,
                            dicts: dict, employees: dict):
    """
    Заполняет календарные планы, решения, замечания для остальных проектов
    (проектов 2, 4, 5, 6), чтобы во всех разделах под любым проектом
    были демонстрационные данные.
    """
    print("  [9/9] Доп. наполнение проектов 2, 4, 5, 6...")
    sections = dicts["sections"]
    work_statuses = dicts["work_statuses"]
    work_types = dicts["work_types"]
    doc_statuses = dicts["doc_statuses"]
    comment_statuses = dicts["comment_statuses"]
    emp = employees

    # Шаблон календарного плана — один для всех проектов
    schedule_template = [
        ("ПЗУ", "Кравцов Михаил Сергеевич", 0, 2),
        ("АР", "Кравцов Михаил Сергеевич", 15, 3),
        ("КР", "Тихонова Ольга Дмитриевна", 40, 3),
        ("ИОС1", "Фролов Денис Александрович", 75, 2),
        ("ИОС2", "Соколова Наталья Юрьевна", 75, 2),
        ("ИОС3", "Новикова Мария Андреевна", 95, 2),
        ("ПОС", "Тихонова Ольга Дмитриевна", 115, 1),
    ]

    # Конфигурация: какие проекты заполнять и с какими параметрами
    # (project_idx, task_idx, start_date, default_status)
    extra_configs = [
        (1, 1, date(2025, 3, 15), "not_started"),  # Деловой центр (был пустой)
        (3, 3, date(2025, 4, 1),  "in_progress"),  # ТРЦ Северный
        (4, 4, date(2025, 2, 15), "in_progress"),  # Поликлиника
        (5, 5, date(2025, 5, 1),  "not_started"),  # Произв. корпус
    ]

    for proj_idx, task_idx, start, default_status in extra_configs:
        p = projects[proj_idx]
        tt = tasks[task_idx]

        # КП — 7 строк по шаблону
        for i, (sec_code, emp_name, offset, priority) in enumerate(schedule_template):
            section = sections[sec_code]
            duration = section.normative_duration_days or 20
            s_date = start + timedelta(days=offset)
            e_date = s_date + timedelta(days=duration)
            control = e_date + timedelta(days=5)

            # Статус: первые 2 раздела — completed для проектов «in_progress»,
            # 3-й — in_progress, остальные — not_started
            if default_status == "in_progress":
                if i < 2:
                    st = "completed"
                elif i == 2:
                    st = "in_progress"
                else:
                    st = "not_started"
            else:
                st = default_status

            existing = (
                db.query(M.ProjectSchedule)
                .filter_by(project_id=p.project_id, section_id=section.section_id)
                .one_or_none()
            )
            if existing is None:
                db.add(M.ProjectSchedule(
                    project_id=p.project_id,
                    technical_task_id=tt.technical_task_id,
                    section_id=section.section_id,
                    employee_id=emp[emp_name].employee_id,
                    work_type_id=work_types["Проектирование"].work_type_id,
                    status_id=work_statuses[st].status_id,
                    start_date=s_date,
                    end_date=e_date,
                    duration_days=duration,
                    control_deadline=control,
                    priority=priority,
                    delay_days=0,
                ))

    db.commit()

    # Шаблоны проектных решений
    decision_templates = {
        1: [  # Деловой центр
            ("ПЗУ", "Кравцов Михаил Сергеевич",
             "Принята схема размещения здания с организацией подземной "
             "автостоянки на 60 машино-мест.", "approved", date(2025, 3, 28)),
            ("АР", "Кравцов Михаил Сергеевич",
             "Фасадные решения — клинкерная плитка по утеплителю, "
             "витражное остекление 1-го этажа.", "on_review", None),
            ("КР", "Тихонова Ольга Дмитриевна",
             "Конструктивная схема — монолитный железобетонный каркас "
             "с консольными вылетами.", "draft", None),
        ],
        2: [  # Школа № 42
            ("АР", "Кравцов Михаил Сергеевич",
             "Сохранение исторического фасада существующего корпуса. "
             "Пристройка спортивного блока — современная архитектура с витражами.",
             "approved", date(2025, 2, 10)),
            ("КР", "Беляев Артём Игоревич",
             "Усиление существующих несущих конструкций углеволокном. "
             "Монолитный каркас пристройки.", "on_review", None),
        ],
        3: [  # ТРЦ Северный
            ("ПЗУ", "Кравцов Михаил Сергеевич",
             "Двухуровневая транспортная развязка, отдельные въезды/выезды для "
             "посетителей и техники.", "approved", date(2025, 4, 20)),
            ("АР", "Кравцов Михаил Сергеевич",
             "Фасад — медиафасад с интегрированным освещением, "
             "атриум высотой 24 м с естественным светом.", "approved", date(2025, 5, 15)),
            ("КР", "Беляев Артём Игоревич",
             "Большепролётные металлические фермы пролётом 36 м над атриумом.",
             "on_review", None),
            ("ИОС3", "Новикова Мария Андреевна",
             "Центральная система кондиционирования с холодильными машинами 2×1200 кВт.",
             "draft", None),
        ],
        4: [  # Поликлиника
            ("АР", "Кравцов Михаил Сергеевич",
             "Раздельные потоки персонала и пациентов с отдельными лифтовыми группами.",
             "approved", date(2025, 3, 10)),
            ("КР", "Тихонова Ольга Дмитриевна",
             "Сборно-монолитный каркас с увеличенными пролётами 7,8 м для "
             "функциональной гибкости.", "approved", date(2025, 4, 5)),
            ("ИОС3", "Новикова Мария Андреевна",
             "Система чистых помещений в операционном блоке (класс ISO 7). "
             "Бактерицидная обработка приточного воздуха.", "on_review", None),
            ("ИОС1", "Фролов Денис Александрович",
             "Электроснабжение — I категория с АВР и ДГУ 250 кВт для аварийных "
             "потребителей.", "on_review", None),
        ],
        5: [  # Произв. корпус
            ("ПЗУ", "Кравцов Михаил Сергеевич",
             "Размещение производственного корпуса параллельно существующим "
             "коммуникациям.", "draft", None),
            ("АР", "Кравцов Михаил Сергеевич",
             "Сэндвич-панели по металлическим прогонам, светопрозрачные элементы "
             "кровли (10% площади).", "draft", None),
        ],
    }

    for proj_idx, decisions in decision_templates.items():
        p = projects[proj_idx]
        for sec_code, emp_name, text, status_code, appr_date in decisions:
            section = sections[sec_code]
            existing = (
                db.query(M.ProjectDecision)
                .filter_by(project_id=p.project_id,
                           section_id=section.section_id,
                           decision_text=text)
                .one_or_none()
            )
            if existing is None:
                db.add(M.ProjectDecision(
                    project_id=p.project_id,
                    section_id=section.section_id,
                    employee_id=emp[emp_name].employee_id,
                    approval_status=doc_statuses[status_code].status_id,
                    decision_text=text,
                    approval_date=appr_date,
                    meets_requirements=(status_code == "approved"),
                ))

    db.commit()

    # Замечания (сводная ведомость) — напрямую, без переноса из источников
    comments_templates = {
        1: [  # Деловой центр
            ("internal_check", "АР", "На фасаде АР-15 не указаны материалы цоколя.",
             "Тихонова Ольга Дмитриевна", date(2025, 4, 10), "in_progress", None),
            ("customer", "АР",
             "Заказчик просит изменить цветовую гамму фасада на более тёмную.",
             None, date(2025, 4, 25), "open", None),
        ],
        2: [  # Школа № 42
            ("internal_check", "КР",
             "Уточнить узлы крепления пристройки к существующему зданию.",
             "Беляев Артём Игоревич", date(2025, 3, 15), "resolved", date(2025, 3, 14)),
            ("customer", "АР",
             "Заказчик просит предусмотреть отдельный вход в спортивный блок.",
             "Кравцов Михаил Сергеевич", date(2025, 4, 1), "in_progress", None),
        ],
        3: [  # ТРЦ Северный
            ("internal_check", "КР",
             "В расчёте металлоконструкций ферм над атриумом не учтена снеговая нагрузка для III снегового района.",
             "Беляев Артём Игоревич", date(2025, 6, 10), "resolved", date(2025, 6, 8)),
            ("expert", "ИОС3",
             "Расчёт холодопроизводительности выполнить с учётом тепловыделений "
             "от людей при максимальной посещаемости.",
             "Новикова Мария Андреевна", date(2025, 7, 1), "in_progress", None),
            ("customer", "АР",
             "Заказчик настаивает на увеличении площади витрин на 1-м этаже.",
             "Кравцов Михаил Сергеевич", date(2025, 5, 30), "open", None),
            ("internal_check", "ПЗУ",
             "Проверить соответствие количества машино-мест нормативу 1 м/м на 50 м² торговой площади.",
             "Кравцов Михаил Сергеевич", date(2025, 5, 1), "resolved", date(2025, 4, 28)),
        ],
        4: [  # Поликлиника
            ("expert", "ИОС3",
             "Уточнить расчёт кратности воздухообмена в операционных по СанПиН 2.1.3678-20.",
             "Новикова Мария Андреевна", date(2025, 8, 1), "in_progress", None),
            ("internal_check", "АР",
             "На листе АР-7 отсутствует деталь узла примыкания кровли к парапету.",
             "Кравцов Михаил Сергеевич", date(2025, 6, 15), "resolved", date(2025, 6, 12)),
            ("customer", "ИОС1",
             "Заказчик просит увеличить мощность ДГУ до 400 кВт.",
             "Фролов Денис Александрович", date(2025, 7, 10), "open", None),
        ],
        5: [  # Произв. корпус
            ("internal_check", "АР",
             "Не указаны типы заполнения оконных проёмов АБК.",
             None, date(2025, 6, 1), "open", None),
        ],
    }

    for proj_idx, comments_data in comments_templates.items():
        p = projects[proj_idx]
        for source, sec_code, text, emp_name, deadline, status_code, close_date in comments_data:
            existing = (
                db.query(M.ProjectComment)
                .filter_by(project_id=p.project_id, comment_text=text)
                .one_or_none()
            )
            if existing is None:
                db.add(M.ProjectComment(
                    project_id=p.project_id,
                    section_id=sections[sec_code].section_id,
                    employee_id=emp[emp_name].employee_id if emp_name else None,
                    status_id=comment_statuses[status_code].status_id,
                    comment_source=source,
                    comment_text=text,
                    received_date=deadline - timedelta(days=20) if deadline else None,
                    deadline_date=deadline,
                    close_date=close_date,
                ))

    db.commit()

def run_seed():
    """Полное наполнение БД демо-данными."""
    print("=" * 60)
    print("SEED: наполнение БД демонстрационными данными")
    print("Подсистема управления проектированием АСУ «ЭталонПроект»")
    print("=" * 60)

    # На случай запуска без alembic — гарантируем наличие таблиц
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        auth = seed_roles_and_users(db)
        org = seed_organization(db)
        dicts = seed_dictionaries(db)
        projects = seed_projects(db, org, org["employees"])
        tasks = seed_technical_tasks(db, projects, dicts)
        seed_schedules(db, projects, tasks, dicts, org["employees"])
        seed_decisions_and_comments(db, projects, dicts, org["employees"])
        seed_input_data(db, projects, dicts, org["employees"])
        seed_extra_project_data(db, projects, tasks, dicts, org["employees"])

        # Итоговая статистика
        print()
        print("=" * 60)
        print("SEED завершён. Содержимое БД:")
        print("=" * 60)
        stats = [
            ("Роли", M.Role), ("Пользователи", M.User),
            ("Заказчики", M.Customer), ("Подразделения", M.Department),
            ("Сотрудники", M.Employee), ("Проектные разделы", M.ProjectSection),
            ("Зависимости разделов", M.SectionDependency),
            ("Статусы документов", M.DocumentStatus),
            ("Статусы замечаний", M.CommentStatus),
            ("Статусы работ", M.WorkStatus),
            ("Нормативные документы", M.NormativeDocument),
            ("Типы работ", M.WorkType),
            ("Проекты", M.Project),
            ("Технические задания", M.TechnicalTask),
            ("Строки календарных планов", M.ProjectSchedule),
            ("Проектные решения", M.ProjectDecision),
            ("Замечания (сводная ведомость)", M.ProjectComment),
            ("Требования заказчика", M.CustomerRequirement),
            ("Градостроительные планы", M.UrbanDevelopmentPlan),
            ("Технические условия", M.TechnicalCondition),
            ("Архитектурные концепции", M.ArchitecturalConcept),
            ("Исходные данные по объекту", M.ObjectInitialData),
            ("Сроки проектирования", M.ProjectDeadline),
            ("Загрузка исполнителей", M.EmployeeWorkload),
            ("Нормативные длительности", M.NormativeWorkDuration),
            ("Результаты внутренней проверки", M.DocumentCheckResult),
            ("Замечания заказчика", M.CustomerComment),
            ("Замечания экспертизы", M.ExpertComment),
        ]
        for label, model in stats:
            cnt = db.query(model).count()
            print(f"  {label:.<42} {cnt}")

        print()
        print("Учётные записи для входа:")
        print("  admin / admin123  — Администратор")
        print("  gip   / gip123    — Сотрудник отдела ГИП")
        print("  lead  / lead123   — Руководитель проекта")
        print("=" * 60)

    except Exception as e:
        db.rollback()
        print(f"\n[ОШИБКА] SEED прерван: {e}", file=sys.stderr)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
