"""
Схемы projects — центральной таблицы из раздела 3.3.5.
"""
from datetime import datetime, date
from typing import Optional, List

from pydantic import Field, model_validator

from app.schemas.base import ORMModel, APIModel
from app.schemas.dictionaries import CustomerRead, EmployeeRead


class ProjectBase(APIModel):
    project_name: str = Field(min_length=1, max_length=500)
    object_name: Optional[str] = Field(default=None, max_length=500)
    customer_id: int
    design_start_date: Optional[date] = None
    design_end_date: Optional[date] = None
    project_status: str = Field(default="draft", max_length=50)
    chief_engineer_id: Optional[int] = None
    project_manager_id: Optional[int] = None
    description: Optional[str] = None

    @model_validator(mode="after")
    def _check_dates(self):
        if self.design_start_date and self.design_end_date:
            if self.design_end_date < self.design_start_date:
                raise ValueError("design_end_date не может быть раньше design_start_date")
        return self


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(APIModel):
    project_name: Optional[str] = Field(default=None, min_length=1, max_length=500)
    object_name: Optional[str] = Field(default=None, max_length=500)
    customer_id: Optional[int] = None
    design_start_date: Optional[date] = None
    design_end_date: Optional[date] = None
    project_status: Optional[str] = Field(default=None, max_length=50)
    chief_engineer_id: Optional[int] = None
    project_manager_id: Optional[int] = None
    description: Optional[str] = None


class ProjectRead(ORMModel):
    """Базовое чтение проекта (для списков)."""
    project_id: int
    project_name: str
    object_name: Optional[str] = None
    customer_id: int
    design_start_date: Optional[date] = None
    design_end_date: Optional[date] = None
    project_status: str
    chief_engineer_id: Optional[int] = None
    project_manager_id: Optional[int] = None
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ProjectReadDetailed(ProjectRead):
    """Детальное чтение проекта (для карточки): со связями на заказчика и сотрудников."""
    customer: Optional[CustomerRead] = None
    chief_engineer: Optional[EmployeeRead] = None
    project_manager: Optional[EmployeeRead] = None
