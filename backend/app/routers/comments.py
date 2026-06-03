"""
Роутер /comments — задача 3.2.4 ВКР (Сводная ведомость устранения замечаний).

Содержит:
- CRUD строк сводной ведомости замечаний
- POST /comments/transfer — перенос замечаний из таблиц-источников (3.2.4)
- PATCH /comments/{id}/close — закрытие замечания (установка close_date)
- GET /comments/project/{id}/print-form — выходная форма Г.4 (SQL из 3.3.7)

SQL-запрос печатной формы из раздела 3.3.7 ВКР:
    SELECT pc.comment_source, pc.comment_text, e.full_name,
           pc.deadline_date, cs.status_name, pc.close_date
    FROM project_comments pc
    LEFT JOIN employees e ON pc.employee_id = e.employee_id
    JOIN comment_statuses cs ON pc.status_id = cs.status_id
    WHERE pc.project_id = :project_id;
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models import (
    ProjectComment, ProjectSection, Employee, CommentStatus, User,
)
from app.auth.dependencies import (
    get_current_user, require_gip_or_admin, require_lead_or_admin, require_gip_or_lead,
)
from app.schemas.comments import (
    ProjectCommentCreate, ProjectCommentUpdate, ProjectCommentRead,
    CommentRowOut, CommentPrintForm,
    TransferCommentsRequest, TransferCommentsResponse,
)
from app.schemas.base import PaginatedResponse, MessageResponse
from app.services.project_service import get_project_header
from app.services.comment_service import transfer_comments


router = APIRouter(prefix="/comments", tags=["comments"])


class CloseCommentRequest(BaseModel):
    """Запрос на закрытие замечания.

    Передаётся только дата закрытия. Статус «Устранено» проставляется
    сервером автоматически — выбор другого статуса при закрытии не предусмотрен.
    """
    close_date: date


def _get_or_404(db: Session, comment_id: int) -> ProjectComment:
    obj = (
        db.query(ProjectComment)
        .options(
            joinedload(ProjectComment.section),
            joinedload(ProjectComment.employee),
            joinedload(ProjectComment.status),
        )
        .filter(ProjectComment.comment_id == comment_id)
        .one_or_none()
    )
    if obj is None:
        raise HTTPException(404, f"Замечание id={comment_id} не найдено")
    return obj


# =========================================================================
# Чтение
# =========================================================================

@router.get(
    "/",
    response_model=PaginatedResponse[ProjectCommentRead],
    summary="Список замечаний",
    dependencies=[Depends(require_gip_or_lead)],
)
def list_comments(
    page: int = 1,
    page_size: int = 100,
    project_id: Optional[int] = None,
    section_id: Optional[int] = None,
    status_id: Optional[int] = None,
    comment_source: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(ProjectComment).options(
        joinedload(ProjectComment.section),
        joinedload(ProjectComment.employee),
        joinedload(ProjectComment.status),
    )
    if project_id is not None:
        q = q.filter(ProjectComment.project_id == project_id)
    if section_id is not None:
        q = q.filter(ProjectComment.section_id == section_id)
    if status_id is not None:
        q = q.filter(ProjectComment.status_id == status_id)
    if comment_source is not None:
        q = q.filter(ProjectComment.comment_source == comment_source)

    total = q.count()
    items = (
        q.order_by(ProjectComment.comment_id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse[ProjectCommentRead](
        items=[ProjectCommentRead.model_validate(i) for i in items],
        total=total, page=page, page_size=page_size,
    )


@router.get(
    "/{comment_id}",
    response_model=ProjectCommentRead,
    summary="Получить замечание",
    dependencies=[Depends(require_gip_or_lead)],
)
def get_comment(comment_id: int, db: Session = Depends(get_db)):
    return ProjectCommentRead.model_validate(_get_or_404(db, comment_id))


# =========================================================================
# Запись
# =========================================================================

@router.post(
    "/",
    response_model=ProjectCommentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить замечание вручную (3.2.4)",
    dependencies=[Depends(require_gip_or_admin)],
)
def create_comment(payload: ProjectCommentCreate, db: Session = Depends(get_db)):
    obj = ProjectComment(**payload.model_dump(exclude_unset=True))
    db.add(obj)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, str(e.orig)[:200])
    db.refresh(obj)
    return ProjectCommentRead.model_validate(_get_or_404(db, obj.comment_id))


@router.patch(
    "/{comment_id}",
    response_model=ProjectCommentRead,
    summary="Обновить замечание",
    dependencies=[Depends(require_gip_or_admin)],
)
def update_comment(comment_id: int, payload: ProjectCommentUpdate, db: Session = Depends(get_db)):
    obj = _get_or_404(db, comment_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, str(e.orig)[:200])
    db.refresh(obj)
    return ProjectCommentRead.model_validate(_get_or_404(db, comment_id))


@router.patch(
    "/{comment_id}/close",
    response_model=ProjectCommentRead,
    summary="Закрыть замечание (установить дату устранения)",
    dependencies=[Depends(require_gip_or_admin)],
)
def close_comment(comment_id: int, payload: CloseCommentRequest, db: Session = Depends(get_db)):
    """
    Закрытие замечания: устанавливает дату закрытия и статус «Устранено».

    Статус выбирается из справочника comment_statuses по коду 'resolved'.
    Если статуса с таким кодом нет — возвращается ошибка 500 (нарушение целостности справочников).
    Операция необратима через эту точку входа — для редактирования закрытых
    замечаний необходимо использовать PUT /comments/{id}.
    """
    obj = _get_or_404(db, comment_id)

    # Жёстко проставляем статус «Устранено» — выбор другого статуса невозможен
    resolved_status = (
        db.query(CommentStatus)
        .filter(CommentStatus.status_code == "resolved")
        .first()
    )
    if resolved_status is None:
        raise HTTPException(
            500,
            "Справочник статусов замечаний не содержит записи 'resolved'. "
            "Обратитесь к администратору системы.",
        )

    obj.close_date = payload.close_date
    obj.status_id = resolved_status.status_id

    db.commit()
    db.refresh(obj)
    return ProjectCommentRead.model_validate(_get_or_404(db, comment_id))


@router.delete(
    "/{comment_id}",
    response_model=MessageResponse,
    summary="Удалить замечание",
    dependencies=[Depends(require_gip_or_admin)],
)
def delete_comment(comment_id: int, db: Session = Depends(get_db)):
    obj = _get_or_404(db, comment_id)
    db.delete(obj)
    db.commit()
    return MessageResponse(message=f"Замечание id={comment_id} удалено")


# =========================================================================
# Перенос замечаний из таблиц-источников (3.2.4)
# =========================================================================

@router.post(
    "/transfer",
    response_model=TransferCommentsResponse,
    summary="Перенести замечания из источников в сводную ведомость (3.2.4)",
    dependencies=[Depends(require_gip_or_admin)],
)
def transfer(payload: TransferCommentsRequest, db: Session = Depends(get_db)):
    """
    Переносит замечания из document_check_results, customer_comments,
    expert_comments в project_comments с указанием источника и статуса "Открыто".

    Уже перенесённые замечания (is_transferred_to_summary=True) пропускаются.
    """
    return transfer_comments(db, payload)


# =========================================================================
# Выходная печатная форма Г.4 (SQL из 3.3.7)
# =========================================================================

@router.get(
    "/project/{project_id}/print-form",
    response_model=CommentPrintForm,
    summary="Данные для печатной формы Г.4 (3.3.7)",
    dependencies=[Depends(require_gip_or_lead)],
)
def get_comment_print_form(project_id: int, db: Session = Depends(get_db)):
    """
    Реализует SQL-запрос из раздела 3.3.7 ВКР:
        SELECT pc.comment_source, pc.comment_text, e.full_name,
               pc.deadline_date, cs.status_name, pc.close_date
        FROM project_comments pc
        LEFT JOIN employees e ON pc.employee_id = e.employee_id
        JOIN comment_statuses cs ON pc.status_id = cs.status_id
        WHERE pc.project_id = :project_id;
    """
    header = get_project_header(db, project_id)

    rows_q = (
        db.query(ProjectComment, ProjectSection, Employee, CommentStatus)
        .outerjoin(ProjectSection, ProjectComment.section_id == ProjectSection.section_id)
        .outerjoin(Employee, ProjectComment.employee_id == Employee.employee_id)
        .join(CommentStatus, ProjectComment.status_id == CommentStatus.status_id)
        .filter(ProjectComment.project_id == project_id)
        .order_by(ProjectComment.comment_id)
        .all()
    )

    rows = []
    for com, sec, emp, cs in rows_q:
        rows.append(CommentRowOut(
            comment_id=com.comment_id,
            comment_source=com.comment_source,
            comment_text=com.comment_text,
            full_name=emp.full_name if emp else None,
            deadline_date=com.deadline_date,
            status_name=cs.status_name,
            close_date=com.close_date,
            section_name=sec.section_name if sec else None,
            received_date=com.received_date,
        ))

    return CommentPrintForm(
        project_id=header["project_id"],
        project_name=header["project_name"],
        customer_name=header["customer_name"],
        chief_engineer_name=header["chief_engineer_name"],
        project_manager_name=header["project_manager_name"],
        rows=rows,
    )


# =========================================================================
# PDF-версия печатной формы Г.4
# =========================================================================

from app.utils.pdf_response import make_pdf_response  # noqa: E402
from app.services.print_service import render_pdf  # noqa: E402


@router.get(
    "/project/{project_id}/print-pdf",
    summary="PDF печатной формы Г.4",
    dependencies=[Depends(require_gip_or_lead)],
    responses={200: {"content": {"application/pdf": {}}}},
)
def get_comment_print_pdf(project_id: int, db: Session = Depends(get_db)):
    """Сгенерировать PDF выходного документа Г.4 (Сводная ведомость замечаний)."""
    data = get_comment_print_form(project_id, db)
    pdf = render_pdf("print/comment.html", {"data": data})
    filename = f"Comments_project_{project_id}.pdf"
    return make_pdf_response(pdf, filename)
