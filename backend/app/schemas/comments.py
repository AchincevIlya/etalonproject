"""
Схемы project_comments - Сводная ведомость устранения замечаний (задача 3.2.4).

Поля строго по таблице 3.3.6.4 ВКР:
  Источник замечания         -> project_comments.comment_source
  Описание замечания         -> project_comments.comment_text
  Ответственный исполнитель  -> employees.full_name
  Срок устранения            -> project_comments.deadline_date
  Статус устранения          -> comment_statuses.status_name
  Дата закрытия замечания    -> project_comments.close_date
"""
from datetime import datetime, date
from typing import Optional, List, Literal

from pydantic import Field

from app.schemas.base import ORMModel, APIModel
from app.schemas.dictionaries import (
    ProjectSectionRead, EmployeeRead, CommentStatusRead,
)


# Источники замечаний — соответствуют 3 таблицам-источникам (3.3.5):
#   internal_check  - document_check_results (внутренняя проверка)
#   customer        - customer_comments (замечания заказчика)
#   expert          - expert_comments (замечания экспертизы)
CommentSource = Literal["internal_check", "customer", "expert"]


class ProjectCommentBase(APIModel):
    project_id: int
    section_id: Optional[int] = None
    decision_id: Optional[int] = None
    employee_id: Optional[int] = None
    status_id: int
    comment_source: CommentSource
    comment_text: str = Field(min_length=1)
    deadline_date: Optional[date] = None
    close_date: Optional[date] = None
    received_date: Optional[date] = None

    # Ссылки на исходные таблицы (если замечание перенесено)
    source_check_id: Optional[int] = None
    source_customer_id: Optional[int] = None
    source_expert_id: Optional[int] = None


class ProjectCommentCreate(ProjectCommentBase):
    pass


class ProjectCommentUpdate(APIModel):
    section_id: Optional[int] = None
    decision_id: Optional[int] = None
    employee_id: Optional[int] = None
    status_id: Optional[int] = None
    comment_source: Optional[CommentSource] = None
    comment_text: Optional[str] = Field(default=None, min_length=1)
    deadline_date: Optional[date] = None
    close_date: Optional[date] = None
    received_date: Optional[date] = None


class ProjectCommentRead(ORMModel):
    comment_id: int
    project_id: int
    section_id: Optional[int] = None
    decision_id: Optional[int] = None
    employee_id: Optional[int] = None
    status_id: int
    comment_source: str
    comment_text: str
    deadline_date: Optional[date] = None
    close_date: Optional[date] = None
    received_date: Optional[date] = None
    source_check_id: Optional[int] = None
    source_customer_id: Optional[int] = None
    source_expert_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    section: Optional[ProjectSectionRead] = None
    employee: Optional[EmployeeRead] = None
    status: Optional[CommentStatusRead] = None


# =========================================================================
# Выходная форма Г.4 — Сводная ведомость устранения замечаний
# (SQL из 3.3.7 ВКР)
# =========================================================================

class CommentRowOut(ORMModel):
    """
    Строка выходного документа "Сводная ведомость устранения замечаний" (макет Г.4).
    Соответствует таблице 3.3.6.4.

    SQL из 3.3.7:
        SELECT pc.comment_source, pc.comment_text, e.full_name,
               pc.deadline_date, cs.status_name, pc.close_date
        FROM project_comments pc
        LEFT JOIN employees e ON pc.employee_id = e.employee_id
        JOIN comment_statuses cs ON pc.status_id = cs.status_id
        WHERE pc.project_id = :project_id;
    """
    comment_id: int

    comment_source: str                 # 3.3.6.4
    comment_text: str                   # 3.3.6.4
    full_name: Optional[str] = None     # 3.3.6.4
    deadline_date: Optional[date] = None  # 3.3.6.4
    status_name: str                    # 3.3.6.4
    close_date: Optional[date] = None   # 3.3.6.4

    # Доп. поля для макета Г.4
    section_name: Optional[str] = None
    received_date: Optional[date] = None


class CommentPrintForm(ORMModel):
    """Полный документ "Сводная ведомость устранения замечаний" для печати (макет Г.4)."""
    project_id: int
    project_name: str
    customer_name: str
    chief_engineer_name: Optional[str] = None
    project_manager_name: Optional[str] = None
    rows: List[CommentRowOut]


# =========================================================================
# Перенос замечаний из таблиц-источников в сводную (3.2.4)
# =========================================================================

class TransferCommentsRequest(APIModel):
    """
    Перенос замечаний из таблиц-источников в project_comments.

    По разделу 3.2.4 ВКР: «В сводную ведомость замечаний переносятся
    данные из document_check_results, customer_comments, expert_comments,
    с указанием источника и установлением статуса 'Открыто'.»
    """
    project_id: int
    sources: List[CommentSource] = Field(
        default_factory=lambda: ["internal_check", "customer", "expert"]
    )


class TransferCommentsResponse(APIModel):
    transferred_internal: int = 0
    transferred_customer: int = 0
    transferred_expert: int = 0
    total: int = 0
