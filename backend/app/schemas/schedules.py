"""
Схемы project_schedules - Календарный план (задача 3.2.2).

Поля строго по таблице 3.3.6.2 ВКР:
  Проектный раздел           -> project_sections.section_name
  Ответственный исполнитель  -> employees.full_name
  Дата начала работ          -> project_schedules.start_date
  Дата окончания работ       -> project_schedules.end_date
  Длительность выполнения    -> project_schedules.duration_days
  Статус выполнения          -> work_statuses.status_name
"""
from datetime import datetime, date
from typing import Optional, List

from pydantic import Field, model_validator

from app.schemas.base import ORMModel, APIModel
from app.schemas.dictionaries import (
    ProjectSectionRead, EmployeeRead, WorkTypeRead, WorkStatusRead,
)


# =========================================================================
# Базовые схемы строки календарного плана
# =========================================================================

class ProjectScheduleBase(APIModel):
    project_id: int
    technical_task_id: Optional[int] = None
    section_id: int
    employee_id: Optional[int] = None
    work_type_id: Optional[int] = None
    status_id: int
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    duration_days: Optional[int] = Field(default=None, ge=0)
    control_deadline: Optional[date] = None  # D_i (3.2.2)
    priority: Optional[int] = Field(default=1, ge=0, le=100)  # w_i (3.2.2)
    delay_days: Optional[int] = Field(default=0, ge=0)  # z_i (3.2.2)
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _check_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date не может быть раньше start_date")
        return self


class ProjectScheduleCreate(ProjectScheduleBase):
    pass


class ProjectScheduleUpdate(APIModel):
    technical_task_id: Optional[int] = None
    section_id: Optional[int] = None
    employee_id: Optional[int] = None
    work_type_id: Optional[int] = None
    status_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    duration_days: Optional[int] = Field(default=None, ge=0)
    control_deadline: Optional[date] = None
    priority: Optional[int] = Field(default=None, ge=0, le=100)
    delay_days: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None


class ProjectScheduleRead(ORMModel):
    schedule_id: int
    project_id: int
    technical_task_id: Optional[int] = None
    section_id: int
    employee_id: Optional[int] = None
    work_type_id: Optional[int] = None
    status_id: int
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    duration_days: Optional[int] = None
    control_deadline: Optional[date] = None
    priority: Optional[int] = None
    delay_days: Optional[int] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    section: Optional[ProjectSectionRead] = None
    employee: Optional[EmployeeRead] = None
    work_type: Optional[WorkTypeRead] = None
    status: Optional[WorkStatusRead] = None


# =========================================================================
# Выходная форма Г.2 — печатная версия календарного плана
# (SQL из 3.3.7 ВКР)
# =========================================================================

class ScheduleRowOut(ORMModel):
    """
    Строка выходного документа "Календарный план проектных работ" (макет Г.2).
    Соответствует таблице 3.3.6.2 и SQL из 3.3.7.
    """
    schedule_id: int

    section_name: str                  # project_sections.section_name (3.3.6.2)
    full_name: Optional[str] = None    # employees.full_name (3.3.6.2)
    start_date: Optional[date] = None  # 3.3.6.2
    end_date: Optional[date] = None    # 3.3.6.2
    duration_days: Optional[int] = None  # 3.3.6.2
    status_name: str                   # work_statuses.status_name (3.3.6.2)

    # Доп. поля для макета Г.2
    section_code: Optional[str] = None
    control_deadline: Optional[date] = None
    delay_days: Optional[int] = None


class SchedulePrintForm(ORMModel):
    """Полный документ "Календарный план" для печати (макет Г.2)."""
    project_id: int
    project_name: str
    customer_name: str
    chief_engineer_name: Optional[str] = None
    project_manager_name: Optional[str] = None
    design_start_date: Optional[date] = None
    design_end_date: Optional[date] = None
    rows: List[ScheduleRowOut]


# =========================================================================
# PuLP-решатель оптимизации календарного плана (мат. модель 3.2.2)
# =========================================================================
# Целевая функция:
#   Z = α·T + β·Σz_i + γ·Σw_i·z_i + δ·Z_F → min
# Где:
#   T   — общая длительность проекта (max(end_date - design_start_date))
#   z_i — просрочка раздела i относительно D_i (control_deadline)
#   w_i — приоритет раздела i
#   Z_F — штраф за нарушение зависимостей (на практике обнуляем через ограничения)
# Ограничения:
#   end_i = start_i + d_i
#   start_i >= max(end_j) по всем j ∈ pred(i)
#   start_i >= a_k (исполнитель доступен) — учитывается через employee_workloads
# =========================================================================

class ScheduleOptimizeRequest(APIModel):
    """
    Запрос на оптимизацию календарного плана.
    Если sections не указан — оптимизация по всем разделам проекта.
    """
    project_id: int
    horizon_start: date = Field(description="Дата старта проекта (от неё считаются работы)")

    # Веса целевой функции (см. формулу выше)
    alpha: float = Field(default=1.0, ge=0, description="Вес общей длительности T")
    beta: float = Field(default=10.0, ge=0, description="Вес суммарной просрочки")
    gamma: float = Field(default=5.0, ge=0, description="Вес взвешенной просрочки w_i·z_i")
    delta: float = Field(default=100.0, ge=0, description="Вес штрафа Z_F")

    horizon_days: int = Field(default=365, ge=1, le=3650, description="Горизонт планирования в днях")
    apply: bool = Field(default=False, description="True - сохранить план в БД; False - dry-run")


class OptimizedRow(APIModel):
    """Одна строка результата оптимизации."""
    schedule_id: Optional[int] = None  # None если строка ещё не существует в БД
    section_id: int
    section_code: str
    section_name: str
    employee_id: Optional[int] = None
    employee_name: Optional[str] = None
    duration_days: int
    start_date: date
    end_date: date
    control_deadline: Optional[date] = None
    delay_days: int = 0
    priority: int = 1


class ScheduleOptimizeResponse(APIModel):
    """Ответ решателя календарного плана."""
    project_id: int
    status: str                           # Optimal / Infeasible / Not Solved
    objective_value: Optional[float] = None  # значение Z
    total_duration_days: int              # T
    total_delay_days: int                 # Σz_i
    weighted_delay: float                 # Σw_i·z_i
    rows: List[OptimizedRow]
    applied: bool = False                 # True если сохранено в БД
    message: Optional[str] = None
