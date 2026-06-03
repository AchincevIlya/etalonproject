"""
Роутер /technical-tasks — задача 3.2.1 ВКР.
Содержит CRUD ТЗ и эндпойнт формирования печатной формы Г.1.

SQL-запрос печатной формы из раздела 3.3.7 ВКР:
    SELECT p.project_name, c.customer_name, tt.design_deadline,
           tt.object_parameters, tt.engineering_requirements,
           tt.special_conditions
    FROM technical_tasks tt
    JOIN projects p ON tt.project_id = p.project_id
    JOIN customers c ON p.customer_id = c.customer_id
    WHERE tt.technical_task_id = :task_id;
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models import TechnicalTask, User, Project, Customer, DocumentStatus, Employee
from app.auth.dependencies import (
    get_current_user, require_gip_or_admin, require_gip_or_lead,
)
from app.schemas.technical_tasks import (
    TechnicalTaskCreate, TechnicalTaskUpdate, TechnicalTaskRead,
    TechnicalTaskPrintForm,
)
from app.schemas.base import PaginatedResponse, MessageResponse


router = APIRouter(prefix="/technical-tasks", tags=["technical_tasks"])


def _get_or_404(db: Session, task_id: int) -> TechnicalTask:
    obj = (
        db.query(TechnicalTask)
        .options(joinedload(TechnicalTask.status))
        .filter(TechnicalTask.technical_task_id == task_id)
        .one_or_none()
    )
    if obj is None:
        raise HTTPException(404, f"ТЗ id={task_id} не найдено")
    return obj


# =========================================================================
# Чтение
# =========================================================================

@router.get(
    "/",
    response_model=PaginatedResponse[TechnicalTaskRead],
    summary="Список технических заданий",
    dependencies=[Depends(require_gip_or_lead)],
)
def list_tasks(
    page: int = 1,
    page_size: int = 50,
    project_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(TechnicalTask).options(joinedload(TechnicalTask.status))
    if project_id is not None:
        q = q.filter(TechnicalTask.project_id == project_id)
    if search:
        q = q.filter(TechnicalTask.task_number.ilike(f"%{search.strip()}%"))
    total = q.count()
    items = q.order_by(TechnicalTask.technical_task_id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse[TechnicalTaskRead](
        items=[TechnicalTaskRead.model_validate(i) for i in items],
        total=total, page=page, page_size=page_size,
    )


@router.get(
    "/{task_id}",
    response_model=TechnicalTaskRead,
    summary="Получить ТЗ",
    dependencies=[Depends(require_gip_or_lead)],
)
def get_task(task_id: int, db: Session = Depends(get_db)):
    return TechnicalTaskRead.model_validate(_get_or_404(db, task_id))


# =========================================================================
# Запись
# =========================================================================

@router.post(
    "/",
    response_model=TechnicalTaskRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать ТЗ (3.2.1)",
)
def create_task(
    payload: TechnicalTaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_gip_or_admin),
):
    proj = db.get(Project, payload.project_id)
    if proj is None:
        raise HTTPException(422, f"Проект id={payload.project_id} не найден")
    data = payload.model_dump(exclude_unset=True)
    obj = TechnicalTask(**data, created_by_id=current_user.user_id)
    db.add(obj)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, str(e.orig)[:200])
    db.refresh(obj)
    return TechnicalTaskRead.model_validate(obj)


@router.patch(
    "/{task_id}",
    response_model=TechnicalTaskRead,
    summary="Обновить ТЗ",
    dependencies=[Depends(require_gip_or_admin)],
)
def update_task(task_id: int, payload: TechnicalTaskUpdate, db: Session = Depends(get_db)):
    obj = _get_or_404(db, task_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return TechnicalTaskRead.model_validate(obj)


@router.delete(
    "/{task_id}",
    response_model=MessageResponse,
    summary="Удалить ТЗ",
    dependencies=[Depends(require_gip_or_admin)],
)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    obj = _get_or_404(db, task_id)
    db.delete(obj)
    db.commit()
    return MessageResponse(message=f"ТЗ id={task_id} удалено")


# =========================================================================
# Выходная печатная форма Г.1 (по SQL из 3.3.7)
# =========================================================================

@router.get(
    "/{task_id}/print-form",
    response_model=TechnicalTaskPrintForm,
    summary="Данные для печатной формы Г.1 (3.3.7)",
    dependencies=[Depends(require_gip_or_lead)],
)
def get_task_print_form(task_id: int, db: Session = Depends(get_db)):
    """
    Реализует SQL-запрос из раздела 3.3.7 ВКР:
        SELECT p.project_name, c.customer_name, tt.design_deadline,
               tt.object_parameters, tt.engineering_requirements,
               tt.special_conditions, ...
        FROM technical_tasks tt
        JOIN projects p ON tt.project_id = p.project_id
        JOIN customers c ON p.customer_id = c.customer_id
        WHERE tt.technical_task_id = :task_id;
    """
    row = (
        db.query(
            TechnicalTask, Project, Customer, DocumentStatus,
            Employee, Employee,
        )
        .join(Project, TechnicalTask.project_id == Project.project_id)
        .join(Customer, Project.customer_id == Customer.customer_id)
        .outerjoin(DocumentStatus, TechnicalTask.status_id == DocumentStatus.status_id)
        .outerjoin(Employee, Project.chief_engineer_id == Employee.employee_id)
        .filter(TechnicalTask.technical_task_id == task_id)
        .one_or_none()
    )
    if row is None:
        raise HTTPException(404, f"ТЗ id={task_id} не найдено")

    # Грузим раздельно ГИП и руководителя через простой запрос
    proj = db.get(Project, row[0].project_id)
    chief = db.get(Employee, proj.chief_engineer_id) if proj.chief_engineer_id else None
    manager = db.get(Employee, proj.project_manager_id) if proj.project_manager_id else None

    tt: TechnicalTask = row[0]
    return TechnicalTaskPrintForm(
        technical_task_id=tt.technical_task_id,
        task_number=tt.task_number,
        task_date=tt.task_date,
        project_name=row[1].project_name,
        customer_name=row[2].customer_name,
        design_deadline=tt.design_deadline,
        object_parameters=tt.object_parameters,
        engineering_requirements=tt.engineering_requirements,
        special_conditions=tt.special_conditions,
        chief_engineer_name=chief.full_name if chief else None,
        project_manager_name=manager.full_name if manager else None,
        status_name=row[3].status_name if row[3] else None,
    )


# =========================================================================
# PDF-версия печатной формы Г.1
# =========================================================================

from app.utils.pdf_response import make_pdf_response  # noqa: E402
from app.services.print_service import render_pdf  # noqa: E402


@router.get(
    "/{task_id}/print-pdf",
    summary="PDF печатной формы Г.1",
    dependencies=[Depends(require_gip_or_lead)],
    responses={200: {"content": {"application/pdf": {}}}},
)
def get_task_print_pdf(task_id: int, db: Session = Depends(get_db)):
    """Сгенерировать PDF выходного документа Г.1 (Техническое задание)."""
    data = get_task_print_form(task_id, db)
    pdf = render_pdf("print/technical_task.html", {"data": data})
    filename = f"TT_{data.task_number}.pdf"
    return make_pdf_response(pdf, filename)
