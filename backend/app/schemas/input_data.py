"""
Схемы для таблиц входной информации (раздел 3.3.5 ВКР).
Используются в формах сбора исходных данных для проектов.
"""
from datetime import datetime, date
from typing import Optional

from pydantic import Field

from app.schemas.base import ORMModel, APIModel


# =========================================================================
# customer_requirements
# =========================================================================

class CustomerRequirementCreate(APIModel):
    project_id: int
    requirement_text: str = Field(min_length=1)
    received_date: Optional[date] = None
    document_reference: Optional[str] = Field(default=None, max_length=255)


class CustomerRequirementRead(ORMModel):
    requirement_id: int
    project_id: int
    requirement_text: str
    received_date: date
    document_reference: Optional[str] = None
    created_at: datetime


# =========================================================================
# urban_development_plans
# =========================================================================

class UrbanDevelopmentPlanCreate(APIModel):
    project_id: int
    plan_number: str = Field(min_length=1, max_length=100)
    issue_date: date
    land_plot_address: Optional[str] = None
    land_plot_area: Optional[float] = Field(default=None, ge=0)
    permitted_use: Optional[str] = None
    notes: Optional[str] = None


class UrbanDevelopmentPlanRead(ORMModel):
    plan_id: int
    project_id: int
    plan_number: str
    issue_date: date
    land_plot_address: Optional[str] = None
    land_plot_area: Optional[float] = None
    permitted_use: Optional[str] = None
    notes: Optional[str] = None


# =========================================================================
# technical_conditions
# =========================================================================

class TechnicalConditionCreate(APIModel):
    project_id: int
    network_type: str = Field(min_length=1, max_length=100)
    issuing_organization: Optional[str] = Field(default=None, max_length=500)
    condition_number: Optional[str] = Field(default=None, max_length=100)
    issue_date: Optional[date] = None
    valid_until: Optional[date] = None
    condition_text: Optional[str] = None


class TechnicalConditionRead(ORMModel):
    condition_id: int
    project_id: int
    network_type: str
    issuing_organization: Optional[str] = None
    condition_number: Optional[str] = None
    issue_date: Optional[date] = None
    valid_until: Optional[date] = None
    condition_text: Optional[str] = None


# =========================================================================
# architectural_concepts
# =========================================================================

class ArchitecturalConceptCreate(APIModel):
    project_id: int
    concept_name: str = Field(min_length=1, max_length=500)
    author: Optional[str] = Field(default=None, max_length=255)
    approval_date: Optional[date] = None
    description: Optional[str] = None


class ArchitecturalConceptRead(ORMModel):
    concept_id: int
    project_id: int
    concept_name: str
    author: Optional[str] = None
    approval_date: Optional[date] = None
    description: Optional[str] = None


# =========================================================================
# object_initial_data
# =========================================================================

class ObjectInitialDataCreate(APIModel):
    project_id: int
    object_type: Optional[str] = Field(default=None, max_length=255)
    total_area: Optional[float] = Field(default=None, ge=0)
    floors: Optional[int] = Field(default=None, ge=0)
    height_m: Optional[float] = Field(default=None, ge=0)
    construction_volume: Optional[float] = Field(default=None, ge=0)
    additional_info: Optional[str] = None


class ObjectInitialDataRead(ORMModel):
    data_id: int
    project_id: int
    object_type: Optional[str] = None
    total_area: Optional[float] = None
    floors: Optional[int] = None
    height_m: Optional[float] = None
    construction_volume: Optional[float] = None
    additional_info: Optional[str] = None


# =========================================================================
# project_deadlines
# =========================================================================

class ProjectDeadlineCreate(APIModel):
    project_id: int
    deadline_type: str = Field(min_length=1, max_length=100)  # contractual / desired / normative
    deadline_date: date
    notes: Optional[str] = None


class ProjectDeadlineRead(ORMModel):
    deadline_id: int
    project_id: int
    deadline_type: str
    deadline_date: date
    notes: Optional[str] = None


# =========================================================================
# employee_workloads (3.2.2)
# =========================================================================

class EmployeeWorkloadCreate(APIModel):
    employee_id: int
    period_start: date
    period_end: date
    workload_factor: float = Field(default=1.0, ge=0, le=10)  # q_k
    available_from: Optional[date] = None  # a_k
    notes: Optional[str] = None


class EmployeeWorkloadRead(ORMModel):
    workload_id: int
    employee_id: int
    period_start: date
    period_end: date
    workload_factor: float
    available_from: Optional[date] = None
    notes: Optional[str] = None


# =========================================================================
# normative_work_durations (3.2.2 — d_i)
# =========================================================================

class NormativeWorkDurationCreate(APIModel):
    section_id: int
    work_type_id: Optional[int] = None
    duration_days: int = Field(ge=1)  # d_i
    object_type: Optional[str] = Field(default=None, max_length=255)
    notes: Optional[str] = None


class NormativeWorkDurationRead(ORMModel):
    duration_id: int
    section_id: int
    work_type_id: Optional[int] = None
    duration_days: int
    object_type: Optional[str] = None
    notes: Optional[str] = None


# =========================================================================
# document_check_results — источник internal_check (3.2.4)
# =========================================================================

class DocumentCheckResultCreate(APIModel):
    project_id: int
    section_id: Optional[int] = None
    check_date: Optional[date] = None
    inspector_id: Optional[int] = None
    discrepancy_text: str = Field(min_length=1)
    notes: Optional[str] = None


class DocumentCheckResultRead(ORMModel):
    check_id: int
    project_id: int
    section_id: Optional[int] = None
    check_date: date
    inspector_id: Optional[int] = None
    discrepancy_text: str
    is_transferred_to_summary: bool
    notes: Optional[str] = None
    created_at: datetime


# =========================================================================
# customer_comments — источник customer (3.2.4)
# =========================================================================

class CustomerCommentCreate(APIModel):
    project_id: int
    section_id: Optional[int] = None
    comment_text: str = Field(min_length=1)
    received_date: Optional[date] = None
    contact_person: Optional[str] = Field(default=None, max_length=255)
    document_reference: Optional[str] = Field(default=None, max_length=255)


class CustomerCommentRead(ORMModel):
    customer_comment_id: int
    project_id: int
    section_id: Optional[int] = None
    comment_text: str
    received_date: date
    contact_person: Optional[str] = None
    document_reference: Optional[str] = None
    is_transferred_to_summary: bool


# =========================================================================
# expert_comments — источник expert (3.2.4)
# =========================================================================

class ExpertCommentCreate(APIModel):
    project_id: int
    section_id: Optional[int] = None
    comment_text: str = Field(min_length=1)
    received_date: Optional[date] = None
    deadline_date: Optional[date] = None
    expert_organization: Optional[str] = Field(default=None, max_length=500)
    expertise_number: Optional[str] = Field(default=None, max_length=100)
    status: Optional[str] = Field(default=None, max_length=50)


class ExpertCommentRead(ORMModel):
    expert_comment_id: int
    project_id: int
    section_id: Optional[int] = None
    comment_text: str
    received_date: date
    deadline_date: Optional[date] = None
    expert_organization: Optional[str] = None
    expertise_number: Optional[str] = None
    status: Optional[str] = None
    is_transferred_to_summary: bool
