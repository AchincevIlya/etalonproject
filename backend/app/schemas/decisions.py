"""
Схемы project_decisions - Ведомость проектных решений (задача 3.2.3).

Поля строго по таблице 3.3.6.3 ВКР:
  Проектный раздел           -> project_sections.section_name
  Проектное решение          -> project_decisions.decision_text
  Ответственный исполнитель  -> employees.full_name
  Статус согласования        -> document_statuses.status_name
  Примечание                 -> project_decisions.notes
"""
from datetime import datetime, date
from typing import Optional, List

from pydantic import Field

from app.schemas.base import ORMModel, APIModel
from app.schemas.dictionaries import (
    ProjectSectionRead, EmployeeRead, DocumentStatusRead,
)


class ProjectDecisionBase(APIModel):
    project_id: int
    section_id: int
    employee_id: Optional[int] = None
    approval_status: Optional[int] = None  # FK на document_statuses
    decision_text: str = Field(min_length=1)
    notes: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    approval_date: Optional[date] = None
    meets_requirements: Optional[bool] = None


class ProjectDecisionCreate(ProjectDecisionBase):
    pass


class ProjectDecisionUpdate(APIModel):
    section_id: Optional[int] = None
    employee_id: Optional[int] = None
    approval_status: Optional[int] = None
    decision_text: Optional[str] = Field(default=None, min_length=1)
    notes: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    approval_date: Optional[date] = None
    meets_requirements: Optional[bool] = None


class ProjectDecisionRead(ORMModel):
    decision_id: int
    project_id: int
    section_id: int
    employee_id: Optional[int] = None
    approval_status: Optional[int] = None
    decision_text: str
    notes: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    approval_date: Optional[date] = None
    meets_requirements: Optional[bool] = None
    created_at: datetime
    updated_at: datetime

    section: Optional[ProjectSectionRead] = None
    employee: Optional[EmployeeRead] = None
    status: Optional[DocumentStatusRead] = None


# =========================================================================
# Выходная форма Г.3 — печатная версия Ведомости проектных решений
# (SQL из 3.3.7 ВКР)
# =========================================================================

class DecisionRowOut(ORMModel):
    """
    Строка выходного документа "Ведомость проектных решений" (макет Г.3).
    Соответствует таблице 3.3.6.3.

    SQL из 3.3.7:
        SELECT ps.section_name, pd.decision_text, e.full_name,
               ds.status_name, pd.notes
        FROM project_decisions pd
        JOIN project_sections ps ON pd.section_id = ps.section_id
        LEFT JOIN employees e ON pd.employee_id = e.employee_id
        LEFT JOIN document_statuses ds ON pd.approval_status = ds.status_id
        WHERE pd.project_id = :project_id;
    """
    decision_id: int

    section_name: str                 # 3.3.6.3
    decision_text: str                # 3.3.6.3
    full_name: Optional[str] = None   # 3.3.6.3
    status_name: Optional[str] = None # 3.3.6.3
    notes: Optional[str] = None       # 3.3.6.3

    # Доп. поля для макета Г.3
    section_code: Optional[str] = None
    approval_date: Optional[date] = None


class DecisionPrintForm(ORMModel):
    """Полный документ "Ведомость проектных решений" для печати (макет Г.3)."""
    project_id: int
    project_name: str
    customer_name: str
    chief_engineer_name: Optional[str] = None
    project_manager_name: Optional[str] = None
    rows: List[DecisionRowOut]
