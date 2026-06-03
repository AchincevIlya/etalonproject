"""
Роутер /schedules — задача 3.2.2 ВКР (Календарный план проектных работ).

Содержит:
- CRUD строк календарного плана
- автоматический расчёт duration_days (end_date - start_date)
- POST /schedules/optimize — запуск PuLP-решателя (мат. модель 3.2.2)
- GET /schedules/project/{id}/print-form — выходная форма Г.2 (SQL из 3.3.7)

SQL-запрос печатной формы из раздела 3.3.7 ВКР:
    SELECT ps.section_name, e.full_name, s.start_date, s.end_date,
           s.duration_days, ws.status_name
    FROM project_schedules s
    JOIN project_sections ps ON s.section_id = ps.section_id
    LEFT JOIN employees e ON s.employee_id = e.employee_id
    JOIN work_statuses ws ON s.status_id = ws.status_id
    WHERE s.project_id = :project_id
    ORDER BY s.start_date;
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models import (
    ProjectSchedule, ProjectSection, Employee, WorkStatus, WorkType, User,
)
from app.auth.dependencies import get_current_user, require_gip_or_admin, require_gip_or_lead
from app.schemas.schedules import (
    ProjectScheduleCreate, ProjectScheduleUpdate, ProjectScheduleRead,
    ScheduleRowOut, SchedulePrintForm,
    ScheduleOptimizeRequest, ScheduleOptimizeResponse,
)
from app.schemas.base import PaginatedResponse, MessageResponse
from app.services.project_service import get_project_header
from app.services.schedule_optimizer import optimize_schedule


router = APIRouter(prefix="/schedules", tags=["schedules"])


def _calc_duration(start, end) -> Optional[int]:
    """Автоматический расчёт длительности в днях (требование 3.2.2)."""
    if start and end:
        return (end - start).days
    return None


def _get_or_404(db: Session, schedule_id: int) -> ProjectSchedule:
    obj = (
        db.query(ProjectSchedule)
        .options(
            joinedload(ProjectSchedule.section),
            joinedload(ProjectSchedule.employee),
            joinedload(ProjectSchedule.work_type),
            joinedload(ProjectSchedule.status),
        )
        .filter(ProjectSchedule.schedule_id == schedule_id)
        .one_or_none()
    )
    if obj is None:
        raise HTTPException(404, f"Строка календарного плана id={schedule_id} не найдена")
    return obj


# =========================================================================
# Чтение
# =========================================================================

@router.get(
    "/",
    response_model=PaginatedResponse[ProjectScheduleRead],
    summary="Список строк календарного плана",
    dependencies=[Depends(require_gip_or_lead)],
)
def list_schedules(
    page: int = 1,
    page_size: int = 100,
    project_id: Optional[int] = None,
    section_id: Optional[int] = None,
    employee_id: Optional[int] = None,
    status_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    q = db.query(ProjectSchedule).options(
        joinedload(ProjectSchedule.section),
        joinedload(ProjectSchedule.employee),
        joinedload(ProjectSchedule.work_type),
        joinedload(ProjectSchedule.status),
    )
    if project_id is not None:
        q = q.filter(ProjectSchedule.project_id == project_id)
    if section_id is not None:
        q = q.filter(ProjectSchedule.section_id == section_id)
    if employee_id is not None:
        q = q.filter(ProjectSchedule.employee_id == employee_id)
    if status_id is not None:
        q = q.filter(ProjectSchedule.status_id == status_id)

    total = q.count()
    # Сортировка по дате начала (требование 3.2.2)
    items = (
        q.order_by(ProjectSchedule.start_date.asc().nullslast(), ProjectSchedule.schedule_id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse[ProjectScheduleRead](
        items=[ProjectScheduleRead.model_validate(i) for i in items],
        total=total, page=page, page_size=page_size,
    )


@router.get(
    "/{schedule_id}",
    response_model=ProjectScheduleRead,
    summary="Получить строку календарного плана",
    dependencies=[Depends(require_gip_or_lead)],
)
def get_schedule(schedule_id: int, db: Session = Depends(get_db)):
    return ProjectScheduleRead.model_validate(_get_or_404(db, schedule_id))


# =========================================================================
# Запись
# =========================================================================

@router.post(
    "/",
    response_model=ProjectScheduleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить строку календарного плана (3.2.2)",
    dependencies=[Depends(require_gip_or_admin)],
)
def create_schedule(payload: ProjectScheduleCreate, db: Session = Depends(get_db)):
    data = payload.model_dump(exclude_unset=True)

    # Автоматический расчёт длительности, если не передана явно (требование 3.2.2)
    if data.get("duration_days") is None:
        calc = _calc_duration(data.get("start_date"), data.get("end_date"))
        if calc is not None:
            data["duration_days"] = calc

    obj = ProjectSchedule(**data)
    db.add(obj)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, str(e.orig)[:200])
    db.refresh(obj)
    return ProjectScheduleRead.model_validate(_get_or_404(db, obj.schedule_id))


@router.patch(
    "/{schedule_id}",
    response_model=ProjectScheduleRead,
    summary="Обновить строку календарного плана",
    dependencies=[Depends(require_gip_or_admin)],
)
def update_schedule(schedule_id: int, payload: ProjectScheduleUpdate, db: Session = Depends(get_db)):
    obj = _get_or_404(db, schedule_id)
    patch = payload.model_dump(exclude_unset=True)
    for k, v in patch.items():
        setattr(obj, k, v)

    # Пересчёт длительности, если изменились даты, но duration_days не передан явно
    if "duration_days" not in patch:
        calc = _calc_duration(obj.start_date, obj.end_date)
        if calc is not None:
            obj.duration_days = calc

    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, str(e.orig)[:200])
    db.refresh(obj)
    return ProjectScheduleRead.model_validate(_get_or_404(db, schedule_id))


@router.delete(
    "/{schedule_id}",
    response_model=MessageResponse,
    summary="Удалить строку календарного плана",
    dependencies=[Depends(require_gip_or_admin)],
)
def delete_schedule(schedule_id: int, db: Session = Depends(get_db)):
    obj = _get_or_404(db, schedule_id)
    db.delete(obj)
    db.commit()
    return MessageResponse(message=f"Строка календарного плана id={schedule_id} удалена")


# =========================================================================
# Оптимизация календарного плана (PuLP, мат. модель 3.2.2)
# =========================================================================

@router.post(
    "/optimize",
    response_model=ScheduleOptimizeResponse,
    summary="Оптимизация календарного плана (PuLP, мат. модель 3.2.2)",
    dependencies=[Depends(require_gip_or_admin)],
)
def optimize(payload: ScheduleOptimizeRequest, db: Session = Depends(get_db)):
    """
    Запускает решатель PuLP по целевой функции из раздела 3.2.2:
        Z = α·T + β·Σz_i + γ·Σw_i·z_i + δ·Z_F → min

    Если apply=False — возвращает план без сохранения (предпросмотр).
    Если apply=True — сохраняет рассчитанные даты в project_schedules.
    """
    return optimize_schedule(db, payload)


# =========================================================================
# Выходная печатная форма Г.2 (SQL из 3.3.7)
# =========================================================================

@router.get(
    "/project/{project_id}/print-form",
    response_model=SchedulePrintForm,
    summary="Данные для печатной формы Г.2 (3.3.7)",
    dependencies=[Depends(require_gip_or_lead)],
)
def get_schedule_print_form(project_id: int, db: Session = Depends(get_db)):
    """
    Реализует SQL-запрос из раздела 3.3.7 ВКР:
        SELECT ps.section_name, e.full_name, s.start_date, s.end_date,
               s.duration_days, ws.status_name
        FROM project_schedules s
        JOIN project_sections ps ON s.section_id = ps.section_id
        LEFT JOIN employees e ON s.employee_id = e.employee_id
        JOIN work_statuses ws ON s.status_id = ws.status_id
        WHERE s.project_id = :project_id
        ORDER BY s.start_date;
    """
    header = get_project_header(db, project_id)

    rows_q = (
        db.query(ProjectSchedule, ProjectSection, Employee, WorkStatus)
        .join(ProjectSection, ProjectSchedule.section_id == ProjectSection.section_id)
        .outerjoin(Employee, ProjectSchedule.employee_id == Employee.employee_id)
        .join(WorkStatus, ProjectSchedule.status_id == WorkStatus.status_id)
        .filter(ProjectSchedule.project_id == project_id)
        .order_by(ProjectSchedule.start_date.asc().nullslast(), ProjectSchedule.schedule_id)
        .all()
    )

    rows = []
    for sch, sec, emp, ws in rows_q:
        rows.append(ScheduleRowOut(
            schedule_id=sch.schedule_id,
            section_name=sec.section_name,
            section_code=sec.section_code,
            full_name=emp.full_name if emp else None,
            start_date=sch.start_date,
            end_date=sch.end_date,
            duration_days=sch.duration_days,
            status_name=ws.status_name,
            control_deadline=sch.control_deadline,
            delay_days=sch.delay_days,
        ))

    return SchedulePrintForm(
        project_id=header["project_id"],
        project_name=header["project_name"],
        customer_name=header["customer_name"],
        chief_engineer_name=header["chief_engineer_name"],
        project_manager_name=header["project_manager_name"],
        design_start_date=header["design_start_date"],
        design_end_date=header["design_end_date"],
        rows=rows,
    )


# =========================================================================
# PDF-версия печатной формы Г.2
# =========================================================================

from app.utils.pdf_response import make_pdf_response  # noqa: E402
from app.services.print_service import render_pdf  # noqa: E402


@router.get(
    "/project/{project_id}/print-pdf",
    summary="PDF печатной формы Г.2",
    dependencies=[Depends(require_gip_or_lead)],
    responses={200: {"content": {"application/pdf": {}}}},
)
def get_schedule_print_pdf(project_id: int, db: Session = Depends(get_db)):
    """Сгенерировать PDF выходного документа Г.2 (Календарный план)."""
    data = get_schedule_print_form(project_id, db)
    pdf = render_pdf("print/schedule.html", {"data": data})
    filename = f"Schedule_project_{project_id}.pdf"
    return make_pdf_response(pdf, filename)
