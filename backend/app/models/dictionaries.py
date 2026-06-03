"""
Справочные таблицы из раздела 3.3.5 ВКР.
Состав строго по тексту:
customers, departments, employees, project_sections, section_dependencies,
document_statuses, comment_statuses, normative_documents, work_types, work_statuses.
"""
from datetime import datetime, date
from typing import Optional, List

from sqlalchemy import (
    String, Integer, DateTime, Date, ForeignKey, Text, Numeric, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Customer(Base):
    """Справочник заказчиков (3.3.5)."""
    __tablename__ = "customers"

    customer_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_name: Mapped[str] = mapped_column(String(500), nullable=False)
    contact_person: Mapped[Optional[str]] = mapped_column(String(255))
    contact_phone: Mapped[Optional[str]] = mapped_column(String(50))
    contact_email: Mapped[Optional[str]] = mapped_column(String(255))
    address: Mapped[Optional[str]] = mapped_column(Text)
    inn: Mapped[Optional[str]] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    projects: Mapped[List["Project"]] = relationship(back_populates="customer")  # noqa: F821


class Department(Base):
    """Справочник подразделений (3.3.5)."""
    __tablename__ = "departments"

    department_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    department_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    department_code: Mapped[Optional[str]] = mapped_column(String(50), unique=True)
    description: Mapped[Optional[str]] = mapped_column(Text)

    employees: Mapped[List["Employee"]] = relationship(back_populates="department")


class Employee(Base):
    """
    Справочник сотрудников (3.3.5).
    Поле full_name используется во всех выходных документах (3.3.6.2-3.3.6.4).
    """
    __tablename__ = "employees"

    employee_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    position: Mapped[Optional[str]] = mapped_column(String(255))
    department_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("departments.department_id", ondelete="SET NULL")
    )
    project_role: Mapped[Optional[str]] = mapped_column(String(255))
    workload: Mapped[Optional[float]] = mapped_column(Numeric(4, 2), default=1.0)  # коэф. q_k (3.2.2)
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    email: Mapped[Optional[str]] = mapped_column(String(255))
    hire_date: Mapped[Optional[date]] = mapped_column(Date)

    department: Mapped[Optional["Department"]] = relationship(back_populates="employees")
    user: Mapped[Optional["User"]] = relationship(  # noqa: F821
        "User", back_populates="employee", uselist=False, foreign_keys="User.employee_id"
    )


class ProjectSection(Base):
    """Справочник проектных разделов (3.3.5). Используется при формировании КП, ВПР, ведомости замечаний."""
    __tablename__ = "project_sections"

    section_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    section_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)  # "АР", "КР", "ОВ"...
    section_name: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    normative_duration_days: Mapped[Optional[int]] = mapped_column(Integer)  # d_i (3.2.2)


class SectionDependency(Base):
    """
    Справочник зависимостей между проектными разделами (3.3.5).
    Реализует p_ij из мат. модели 3.2.2.
    """
    __tablename__ = "section_dependencies"
    __table_args__ = (
        UniqueConstraint("section_id", "depends_on_section_id", name="uq_section_dep"),
    )

    dependency_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    section_id: Mapped[int] = mapped_column(
        ForeignKey("project_sections.section_id", ondelete="CASCADE"), nullable=False
    )
    depends_on_section_id: Mapped[int] = mapped_column(
        ForeignKey("project_sections.section_id", ondelete="CASCADE"), nullable=False
    )
    description: Mapped[Optional[str]] = mapped_column(Text)

    section: Mapped["ProjectSection"] = relationship(foreign_keys=[section_id])
    depends_on_section: Mapped["ProjectSection"] = relationship(foreign_keys=[depends_on_section_id])


class DocumentStatus(Base):
    """Справочник статусов документов (3.3.5). Используется в 3.3.6.3."""
    __tablename__ = "document_statuses"

    status_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    status_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    status_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class CommentStatus(Base):
    """Справочник статусов замечаний (3.3.5). Используется в 3.3.6.4."""
    __tablename__ = "comment_statuses"

    status_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    status_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    status_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class NormativeDocument(Base):
    """Справочник нормативных документов (3.3.5). Например, СП, ГОСТ."""
    __tablename__ = "normative_documents"

    norm_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    norm_code: Mapped[str] = mapped_column(String(100), nullable=False)
    norm_name: Mapped[str] = mapped_column(String(500), nullable=False)
    approval_year: Mapped[Optional[int]] = mapped_column(Integer)
    description: Mapped[Optional[str]] = mapped_column(Text)


class WorkType(Base):
    """Справочник типов работ (3.3.5)."""
    __tablename__ = "work_types"

    work_type_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    work_type_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[Optional[str]] = mapped_column(Text)


class WorkStatus(Base):
    """Справочник статусов выполнения работ (3.3.5). Используется в 3.3.6.2."""
    __tablename__ = "work_statuses"

    status_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    status_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    status_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
