"""
Схемы technical_tasks - Техническое задание (задача 3.2.1).

Поля строго по таблице 3.3.6.1 ВКР:
  Наименование проекта  -> projects.project_name
  Заказчик              -> customers.customer_name
  Срок проектирования   -> technical_tasks.design_deadline
  Основные параметры    -> technical_tasks.object_parameters
  Инженерные требования -> technical_tasks.engineering_requirements
  Особые условия        -> technical_tasks.special_conditions
"""
from datetime import datetime, date
from typing import Optional

from pydantic import Field

from app.schemas.base import ORMModel, APIModel
from app.schemas.dictionaries import DocumentStatusRead


class TechnicalTaskBase(APIModel):
    task_number: str = Field(min_length=1, max_length=50)
    task_date: Optional[date] = None
    project_id: int
    design_deadline: Optional[date] = None
    object_parameters: Optional[str] = None
    engineering_requirements: Optional[str] = None
    special_conditions: Optional[str] = None
    status_id: Optional[int] = None


class TechnicalTaskCreate(TechnicalTaskBase):
    pass


class TechnicalTaskUpdate(APIModel):
    task_number: Optional[str] = Field(default=None, min_length=1, max_length=50)
    task_date: Optional[date] = None
    design_deadline: Optional[date] = None
    object_parameters: Optional[str] = None
    engineering_requirements: Optional[str] = None
    special_conditions: Optional[str] = None
    status_id: Optional[int] = None


class TechnicalTaskRead(ORMModel):
    technical_task_id: int
    task_number: str
    task_date: date
    project_id: int
    design_deadline: Optional[date] = None
    object_parameters: Optional[str] = None
    engineering_requirements: Optional[str] = None
    special_conditions: Optional[str] = None
    status_id: Optional[int] = None
    created_by_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    status: Optional[DocumentStatusRead] = None


# =========================================================================
# Выходная форма Г.1 — печатная версия ТЗ
# (формируется SQL-запросом раздела 3.3.7 ВКР)
# =========================================================================

class TechnicalTaskPrintForm(ORMModel):
    """
    Выходной документ "Техническое задание на проектирование" (макет Г.1).

    Соответствует SQL из 3.3.7:
        SELECT p.project_name, c.customer_name, tt.design_deadline,
               tt.object_parameters, tt.engineering_requirements,
               tt.special_conditions
        FROM technical_tasks tt
        JOIN projects p ON tt.project_id = p.project_id
        JOIN customers c ON p.customer_id = c.customer_id
        WHERE tt.technical_task_id = :task_id;
    """
    technical_task_id: int
    task_number: str
    task_date: date

    # Поля из 3.3.6.1 (JOIN с projects + customers)
    project_name: str             # projects.project_name
    customer_name: str            # customers.customer_name
    design_deadline: Optional[date] = None
    object_parameters: Optional[str] = None
    engineering_requirements: Optional[str] = None
    special_conditions: Optional[str] = None

    # Реквизиты подписей в макете Г.1
    chief_engineer_name: Optional[str] = None    # employees.full_name (ГИП)
    project_manager_name: Optional[str] = None   # employees.full_name (Руководитель)

    status_name: Optional[str] = None
