"""
Роутер /decisions — задача 3.2.3 ВКР (Ведомость проектных решений).

Содержит:
- CRUD строк ведомости проектных решений
- PATCH /decisions/{id}/approve — согласование (доступ: lead/admin)
- GET /decisions/project/{id}/print-form — выходная форма Г.3 (SQL из 3.3.7)

SQL-запрос печатной формы из раздела 3.3.7 ВКР:
    SELECT ps.section_name, pd.decision_text, e.full_name,
           ds.status_name, pd.notes
    FROM project_decisions pd
    JOIN project_sections ps ON pd.section_id = ps.section_id
    LEFT JOIN employees e ON pd.employee_id = e.employee_id
    LEFT JOIN document_statuses ds ON pd.approval_status = ds.status_id
    WHERE pd.project_id = :project_id;
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models import (
    ProjectDecision, ProjectSection, Employee, DocumentStatus, User,
)
from app.auth.dependencies import (
    get_current_user, require_gip_or_admin, require_lead_or_admin, require_gip_or_lead,
)
from app.schemas.decisions import (
    ProjectDecisionCreate, ProjectDecisionUpdate, ProjectDecisionRead,
    DecisionRowOut, DecisionPrintForm,
)
from app.schemas.base import PaginatedResponse, MessageResponse
from app.services.project_service import get_project_header


router = APIRouter(prefix="/decisions", tags=["decisions"])


class ApprovalRequest(BaseModel):
    """Запрос на согласование проектного решения."""
    approval_status: int          # FK на document_statuses
    approval_date: Optional[date] = None
    notes: Optional[str] = None


def _get_or_404(db: Session, decision_id: int) -> ProjectDecision:
    obj = (
        db.query(ProjectDecision)
        .options(
            joinedload(ProjectDecision.section),
            joinedload(ProjectDecision.employee),
            joinedload(ProjectDecision.status),
        )
        .filter(ProjectDecision.decision_id == decision_id)
        .one_or_none()
    )
    if obj is None:
        raise HTTPException(404, f"Проектное решение id={decision_id} не найдено")
    return obj


# =========================================================================
# Чтение
# =========================================================================

@router.get(
    "/",
    response_model=PaginatedResponse[ProjectDecisionRead],
    summary="Список проектных решений",
    dependencies=[Depends(require_gip_or_lead)],
)
def list_decisions(
    page: int = 1,
    page_size: int = 100,
    project_id: Optional[int] = None,
    section_id: Optional[int] = None,
    approval_status: Optional[int] = None,
    db: Session = Depends(get_db),
):
    q = db.query(ProjectDecision).options(
        joinedload(ProjectDecision.section),
        joinedload(ProjectDecision.employee),
        joinedload(ProjectDecision.status),
    )
    if project_id is not None:
        q = q.filter(ProjectDecision.project_id == project_id)
    if section_id is not None:
        q = q.filter(ProjectDecision.section_id == section_id)
    if approval_status is not None:
        q = q.filter(ProjectDecision.approval_status == approval_status)

    total = q.count()
    items = (
        q.order_by(ProjectDecision.decision_id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse[ProjectDecisionRead](
        items=[ProjectDecisionRead.model_validate(i) for i in items],
        total=total, page=page, page_size=page_size,
    )


@router.get(
    "/{decision_id}",
    response_model=ProjectDecisionRead,
    summary="Получить проектное решение",
    dependencies=[Depends(require_gip_or_lead)],
)
def get_decision(decision_id: int, db: Session = Depends(get_db)):
    return ProjectDecisionRead.model_validate(_get_or_404(db, decision_id))


# =========================================================================
# Запись
# =========================================================================

@router.post(
    "/",
    response_model=ProjectDecisionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить проектное решение (3.2.3)",
    dependencies=[Depends(require_gip_or_admin)],
)
def create_decision(payload: ProjectDecisionCreate, db: Session = Depends(get_db)):
    obj = ProjectDecision(**payload.model_dump(exclude_unset=True))
    db.add(obj)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, str(e.orig)[:200])
    db.refresh(obj)
    return ProjectDecisionRead.model_validate(_get_or_404(db, obj.decision_id))


@router.patch(
    "/{decision_id}",
    response_model=ProjectDecisionRead,
    summary="Обновить проектное решение",
    dependencies=[Depends(require_gip_or_admin)],
)
def update_decision(decision_id: int, payload: ProjectDecisionUpdate, db: Session = Depends(get_db)):
    obj = _get_or_404(db, decision_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, str(e.orig)[:200])
    db.refresh(obj)
    return ProjectDecisionRead.model_validate(_get_or_404(db, decision_id))


@router.patch(
    "/{decision_id}/approve",
    response_model=ProjectDecisionRead,
    summary="Согласовать проектное решение (lead/admin)",
    dependencies=[Depends(require_lead_or_admin)],
)
def approve_decision(decision_id: int, payload: ApprovalRequest, db: Session = Depends(get_db)):
    """
    Установить статус согласования проектного решения.
    Доступ — руководитель проекта или администратор (бриф: «согласование»).
    """
    obj = _get_or_404(db, decision_id)

    ds = db.get(DocumentStatus, payload.approval_status)
    if ds is None:
        raise HTTPException(422, f"Статус document_statuses id={payload.approval_status} не найден")

    obj.approval_status = payload.approval_status
    obj.approval_date = payload.approval_date or date.today()
    if payload.notes is not None:
        obj.notes = payload.notes

    db.commit()
    db.refresh(obj)
    return ProjectDecisionRead.model_validate(_get_or_404(db, decision_id))


@router.delete(
    "/{decision_id}",
    response_model=MessageResponse,
    summary="Удалить проектное решение",
    dependencies=[Depends(require_gip_or_admin)],
)
def delete_decision(decision_id: int, db: Session = Depends(get_db)):
    obj = _get_or_404(db, decision_id)
    db.delete(obj)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, f"На решение ссылаются другие записи: {str(e.orig)[:200]}")
    return MessageResponse(message=f"Проектное решение id={decision_id} удалено")


# =========================================================================
# Выходная печатная форма Г.3 (SQL из 3.3.7)
# =========================================================================

@router.get(
    "/project/{project_id}/print-form",
    response_model=DecisionPrintForm,
    summary="Данные для печатной формы Г.3 (3.3.7)",
    dependencies=[Depends(require_gip_or_lead)],
)
def get_decision_print_form(project_id: int, db: Session = Depends(get_db)):
    """
    Реализует SQL-запрос из раздела 3.3.7 ВКР:
        SELECT ps.section_name, pd.decision_text, e.full_name,
               ds.status_name, pd.notes
        FROM project_decisions pd
        JOIN project_sections ps ON pd.section_id = ps.section_id
        LEFT JOIN employees e ON pd.employee_id = e.employee_id
        LEFT JOIN document_statuses ds ON pd.approval_status = ds.status_id
        WHERE pd.project_id = :project_id;
    """
    header = get_project_header(db, project_id)

    rows_q = (
        db.query(ProjectDecision, ProjectSection, Employee, DocumentStatus)
        .join(ProjectSection, ProjectDecision.section_id == ProjectSection.section_id)
        .outerjoin(Employee, ProjectDecision.employee_id == Employee.employee_id)
        .outerjoin(DocumentStatus, ProjectDecision.approval_status == DocumentStatus.status_id)
        .filter(ProjectDecision.project_id == project_id)
        .order_by(ProjectDecision.decision_id)
        .all()
    )

    rows = []
    for dec, sec, emp, ds in rows_q:
        rows.append(DecisionRowOut(
            decision_id=dec.decision_id,
            section_name=sec.section_name,
            section_code=sec.section_code,
            decision_text=dec.decision_text,
            full_name=emp.full_name if emp else None,
            status_name=ds.status_name if ds else None,
            notes=dec.notes,
            approval_date=dec.approval_date,
        ))

    return DecisionPrintForm(
        project_id=header["project_id"],
        project_name=header["project_name"],
        customer_name=header["customer_name"],
        chief_engineer_name=header["chief_engineer_name"],
        project_manager_name=header["project_manager_name"],
        rows=rows,
    )


# =========================================================================
# PDF-версия печатной формы Г.3
# =========================================================================

from app.utils.pdf_response import make_pdf_response  # noqa: E402
from app.services.print_service import render_pdf  # noqa: E402


@router.get(
    "/project/{project_id}/print-pdf",
    summary="PDF печатной формы Г.3",
    dependencies=[Depends(require_gip_or_lead)],
    responses={200: {"content": {"application/pdf": {}}}},
)
def get_decision_print_pdf(project_id: int, db: Session = Depends(get_db)):
    """Сгенерировать PDF выходного документа Г.3 (Ведомость проектных решений)."""
    data = get_decision_print_form(project_id, db)
    pdf = render_pdf("print/decision.html", {"data": data})
    filename = f"Decisions_project_{project_id}.pdf"
    return make_pdf_response(pdf, filename)
