"""
Сервис переноса замечаний из таблиц-источников в сводную ведомость (3.2.4).

По разделу 3.2.4 ВКР: «В сводную ведомость замечаний переносятся данные из
document_check_results, customer_comments и expert_comments, с указанием
источника и установлением статуса "Открыто".»

Источники (3.3.5):
    internal_check  -> document_check_results
    customer        -> customer_comments
    expert          -> expert_comments
"""
from datetime import date

from sqlalchemy.orm import Session

from app.models import (
    ProjectComment,
    DocumentCheckResult,
    CustomerComment,
    ExpertComment,
    CommentStatus,
)
from app.schemas.comments import TransferCommentsRequest, TransferCommentsResponse


# Код статуса "Открыто" по умолчанию для новых замечаний
_OPEN_STATUS_CODES = ("open", "new", "registered")


def _get_open_status(db: Session) -> CommentStatus:
    """
    Найти статус "Открыто" в справочнике comment_statuses.
    Если не найден по коду — берём первый по sort_order.
    """
    st = (
        db.query(CommentStatus)
        .filter(CommentStatus.status_code.in_(_OPEN_STATUS_CODES))
        .order_by(CommentStatus.sort_order)
        .first()
    )
    if st is None:
        st = db.query(CommentStatus).order_by(CommentStatus.sort_order).first()
    if st is None:
        st = db.query(CommentStatus).first()
    return st


def transfer_comments(
    db: Session, request: TransferCommentsRequest
) -> TransferCommentsResponse:
    """
    Перенести замечания из таблиц-источников в project_comments.

    Замечания, уже перенесённые ранее (is_transferred_to_summary=True),
    повторно не переносятся.
    """
    open_status = _get_open_status(db)
    if open_status is None:
        # Нет ни одного статуса замечаний — перенос невозможен
        return TransferCommentsResponse(total=0)

    resp = TransferCommentsResponse()

    # --- 1. Внутренняя проверка (document_check_results) ---
    if "internal_check" in request.sources:
        rows = (
            db.query(DocumentCheckResult)
            .filter(
                DocumentCheckResult.project_id == request.project_id,
                DocumentCheckResult.is_transferred_to_summary == False,  # noqa: E712
            )
            .all()
        )
        for r in rows:
            db.add(ProjectComment(
                project_id=r.project_id,
                section_id=r.section_id,
                employee_id=r.inspector_id,
                status_id=open_status.status_id,
                comment_source="internal_check",
                comment_text=r.discrepancy_text,
                received_date=r.check_date,
                source_check_id=r.check_id,
            ))
            r.is_transferred_to_summary = True
            resp.transferred_internal += 1

    # --- 2. Замечания заказчика (customer_comments) ---
    if "customer" in request.sources:
        rows = (
            db.query(CustomerComment)
            .filter(
                CustomerComment.project_id == request.project_id,
                CustomerComment.is_transferred_to_summary == False,  # noqa: E712
            )
            .all()
        )
        for r in rows:
            db.add(ProjectComment(
                project_id=r.project_id,
                section_id=r.section_id,
                status_id=open_status.status_id,
                comment_source="customer",
                comment_text=r.comment_text,
                received_date=r.received_date,
                source_customer_id=r.customer_comment_id,
            ))
            r.is_transferred_to_summary = True
            resp.transferred_customer += 1

    # --- 3. Замечания экспертизы (expert_comments) ---
    if "expert" in request.sources:
        rows = (
            db.query(ExpertComment)
            .filter(
                ExpertComment.project_id == request.project_id,
                ExpertComment.is_transferred_to_summary == False,  # noqa: E712
            )
            .all()
        )
        for r in rows:
            db.add(ProjectComment(
                project_id=r.project_id,
                section_id=r.section_id,
                status_id=open_status.status_id,
                comment_source="expert",
                comment_text=r.comment_text,
                received_date=r.received_date,
                deadline_date=r.deadline_date,
                source_expert_id=r.expert_comment_id,
            ))
            r.is_transferred_to_summary = True
            resp.transferred_expert += 1

    db.commit()
    resp.total = (
        resp.transferred_internal
        + resp.transferred_customer
        + resp.transferred_expert
    )
    return resp
