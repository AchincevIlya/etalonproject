"""
Схемы справочников (раздел 3.3.5 ВКР).
"""
from datetime import datetime, date
from typing import Optional

from pydantic import Field, EmailStr

from app.schemas.base import ORMModel, APIModel


# =========================================================================
# Customers
# =========================================================================

class CustomerBase(APIModel):
    customer_name: str = Field(min_length=1, max_length=500)
    contact_person: Optional[str] = Field(default=None, max_length=255)
    contact_phone: Optional[str] = Field(default=None, max_length=50)
    contact_email: Optional[EmailStr] = None
    address: Optional[str] = None
    inn: Optional[str] = Field(default=None, max_length=20)


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(APIModel):
    customer_name: Optional[str] = Field(default=None, min_length=1, max_length=500)
    contact_person: Optional[str] = Field(default=None, max_length=255)
    contact_phone: Optional[str] = Field(default=None, max_length=50)
    contact_email: Optional[EmailStr] = None
    address: Optional[str] = None
    inn: Optional[str] = Field(default=None, max_length=20)


class CustomerRead(ORMModel):
    customer_id: int
    customer_name: str
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    address: Optional[str] = None
    inn: Optional[str] = None
    created_at: datetime


# =========================================================================
# Departments
# =========================================================================

class DepartmentBase(APIModel):
    department_name: str = Field(min_length=1, max_length=255)
    department_code: Optional[str] = Field(default=None, max_length=50)
    description: Optional[str] = None


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentUpdate(APIModel):
    department_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    department_code: Optional[str] = Field(default=None, max_length=50)
    description: Optional[str] = None


class DepartmentRead(ORMModel):
    department_id: int
    department_name: str
    department_code: Optional[str] = None
    description: Optional[str] = None


# =========================================================================
# Employees
# =========================================================================

class EmployeeBase(APIModel):
    full_name: str = Field(min_length=1, max_length=255)
    position: Optional[str] = Field(default=None, max_length=255)
    department_id: Optional[int] = None
    project_role: Optional[str] = Field(default=None, max_length=255)
    workload: Optional[float] = Field(default=1.0, ge=0, le=10)  # q_k (3.2.2)
    phone: Optional[str] = Field(default=None, max_length=50)
    email: Optional[EmailStr] = None
    hire_date: Optional[date] = None


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(APIModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    position: Optional[str] = Field(default=None, max_length=255)
    department_id: Optional[int] = None
    project_role: Optional[str] = Field(default=None, max_length=255)
    workload: Optional[float] = Field(default=None, ge=0, le=10)
    phone: Optional[str] = Field(default=None, max_length=50)
    email: Optional[EmailStr] = None
    hire_date: Optional[date] = None


class EmployeeRead(ORMModel):
    employee_id: int
    full_name: str
    position: Optional[str] = None
    department_id: Optional[int] = None
    project_role: Optional[str] = None
    workload: Optional[float] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    hire_date: Optional[date] = None
    department: Optional[DepartmentRead] = None


# =========================================================================
# Project sections
# =========================================================================

class ProjectSectionBase(APIModel):
    section_code: str = Field(min_length=1, max_length=50)  # "АР", "КР", ...
    section_name: str = Field(min_length=1, max_length=500)
    description: Optional[str] = None
    normative_duration_days: Optional[int] = Field(default=None, ge=1)  # d_i (3.2.2)


class ProjectSectionCreate(ProjectSectionBase):
    pass


class ProjectSectionUpdate(APIModel):
    section_code: Optional[str] = Field(default=None, min_length=1, max_length=50)
    section_name: Optional[str] = Field(default=None, min_length=1, max_length=500)
    description: Optional[str] = None
    normative_duration_days: Optional[int] = Field(default=None, ge=1)


class ProjectSectionRead(ORMModel):
    section_id: int
    section_code: str
    section_name: str
    description: Optional[str] = None
    normative_duration_days: Optional[int] = None


# =========================================================================
# Section dependencies
# =========================================================================

class SectionDependencyBase(APIModel):
    section_id: int
    depends_on_section_id: int
    description: Optional[str] = None


class SectionDependencyCreate(SectionDependencyBase):
    pass


class SectionDependencyRead(ORMModel):
    dependency_id: int
    section_id: int
    depends_on_section_id: int
    description: Optional[str] = None


# =========================================================================
# Document statuses (для согласования)
# =========================================================================

class DocumentStatusBase(APIModel):
    status_code: str = Field(min_length=1, max_length=50)
    status_name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    sort_order: int = 0


class DocumentStatusCreate(DocumentStatusBase):
    pass


class DocumentStatusRead(ORMModel):
    status_id: int
    status_code: str
    status_name: str
    description: Optional[str] = None
    sort_order: int


# =========================================================================
# Comment statuses (для замечаний)
# =========================================================================

class CommentStatusBase(APIModel):
    status_code: str = Field(min_length=1, max_length=50)
    status_name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    sort_order: int = 0


class CommentStatusCreate(CommentStatusBase):
    pass


class CommentStatusRead(ORMModel):
    status_id: int
    status_code: str
    status_name: str
    description: Optional[str] = None
    sort_order: int


# =========================================================================
# Normative documents
# =========================================================================

class NormativeDocumentBase(APIModel):
    norm_code: str = Field(min_length=1, max_length=100)
    norm_name: str = Field(min_length=1, max_length=500)
    approval_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    description: Optional[str] = None


class NormativeDocumentCreate(NormativeDocumentBase):
    pass


class NormativeDocumentRead(ORMModel):
    norm_id: int
    norm_code: str
    norm_name: str
    approval_year: Optional[int] = None
    description: Optional[str] = None


# =========================================================================
# Work types
# =========================================================================

class WorkTypeBase(APIModel):
    work_type_name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None


class WorkTypeCreate(WorkTypeBase):
    pass


class WorkTypeRead(ORMModel):
    work_type_id: int
    work_type_name: str
    description: Optional[str] = None


# =========================================================================
# Work statuses
# =========================================================================

class WorkStatusBase(APIModel):
    status_code: str = Field(min_length=1, max_length=50)
    status_name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    sort_order: int = 0


class WorkStatusCreate(WorkStatusBase):
    pass


class WorkStatusRead(ORMModel):
    status_id: int
    status_code: str
    status_name: str
    description: Optional[str] = None
    sort_order: int
