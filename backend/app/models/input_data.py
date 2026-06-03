"""
Таблицы входной информации из раздела 3.3.5 ВКР.

Цитата: "Таблицы входной информации применяются для хранения исходных данных,
используемых при формировании документов: customer_requirements,
urban_development_plans, technical_conditions, architectural_concepts,
object_initial_data, project_deadlines, employee_workloads,
normative_work_durations, document_check_results, customer_comments,
expert_comments."
"""
from datetime import datetime, date
from typing import Optional

from sqlalchemy import String, Integer, DateTime, Date, ForeignKey, Text, Numeric, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


# ============= Входные документы для ТЗ (3.2.1) ==============================

class CustomerRequirement(Base):
    """Требования заказчика (исходный документ для ТЗ, 3.2.1)."""
    __tablename__ = "customer_requirements"

    requirement_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    requirement_text: Mapped[str] = mapped_column(Text, nullable=False)
    received_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    document_reference: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class UrbanDevelopmentPlan(Base):
    """Градостроительный план земельного участка (3.2.1)."""
    __tablename__ = "urban_development_plans"

    plan_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    plan_number: Mapped[str] = mapped_column(String(100), nullable=False)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    land_plot_address: Mapped[Optional[str]] = mapped_column(Text)
    land_plot_area: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    permitted_use: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class TechnicalCondition(Base):
    """Технические условия на подключение инженерных сетей (3.2.1)."""
    __tablename__ = "technical_conditions"

    condition_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    network_type: Mapped[str] = mapped_column(String(100), nullable=False)  # эл-во/вода/тепло/газ
    issuing_organization: Mapped[Optional[str]] = mapped_column(String(500))
    condition_number: Mapped[Optional[str]] = mapped_column(String(100))
    issue_date: Mapped[Optional[date]] = mapped_column(Date)
    valid_until: Mapped[Optional[date]] = mapped_column(Date)
    condition_text: Mapped[Optional[str]] = mapped_column(Text)


class ArchitecturalConcept(Base):
    """Архитектурная концепция объекта (3.2.1)."""
    __tablename__ = "architectural_concepts"

    concept_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    concept_name: Mapped[str] = mapped_column(String(500), nullable=False)
    author: Mapped[Optional[str]] = mapped_column(String(255))
    approval_date: Mapped[Optional[date]] = mapped_column(Date)
    description: Mapped[Optional[str]] = mapped_column(Text)


class ObjectInitialData(Base):
    """Исходные данные по объекту строительства (3.2.1)."""
    __tablename__ = "object_initial_data"

    data_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    object_type: Mapped[Optional[str]] = mapped_column(String(255))
    total_area: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    floors: Mapped[Optional[int]] = mapped_column(Integer)
    height_m: Mapped[Optional[float]] = mapped_column(Numeric(8, 2))
    construction_volume: Mapped[Optional[float]] = mapped_column(Numeric(14, 2))
    additional_info: Mapped[Optional[str]] = mapped_column(Text)


class ProjectDeadline(Base):
    """Сведения о сроках выполнения проектных работ (3.2.1)."""
    __tablename__ = "project_deadlines"

    deadline_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    deadline_type: Mapped[str] = mapped_column(String(100), nullable=False)
    deadline_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ============= Входные документы для календарного плана (3.2.2) ==============

class EmployeeWorkload(Base):
    """Данные о загрузке исполнителей (3.2.2)."""
    __tablename__ = "employee_workloads"

    workload_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="CASCADE"), nullable=False
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    workload_factor: Mapped[float] = mapped_column(Numeric(4, 2), default=1.0, nullable=False)  # q_k
    available_from: Mapped[Optional[date]] = mapped_column(Date)  # a_k
    notes: Mapped[Optional[str]] = mapped_column(Text)


class NormativeWorkDuration(Base):
    """Нормативные длительности выполнения работ (3.2.2)."""
    __tablename__ = "normative_work_durations"

    duration_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    section_id: Mapped[int] = mapped_column(
        ForeignKey("project_sections.section_id", ondelete="CASCADE"), nullable=False
    )
    work_type_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("work_types.work_type_id", ondelete="SET NULL")
    )
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)  # d_i
    object_type: Mapped[Optional[str]] = mapped_column(String(255))
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ============= Входные документы для сводной ведомости замечаний (3.2.4) =====

class DocumentCheckResult(Base):
    """
    Результаты внутренней проверки проектной документации (3.2.4).
    Источник замечаний типа 'internal_check'.
    """
    __tablename__ = "document_check_results"

    check_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    section_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("project_sections.section_id", ondelete="SET NULL")
    )
    check_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    inspector_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="SET NULL")
    )
    discrepancy_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_transferred_to_summary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class CustomerComment(Base):
    """Замечания заказчика (3.2.4). Источник замечаний типа 'customer'."""
    __tablename__ = "customer_comments"

    customer_comment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    section_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("project_sections.section_id", ondelete="SET NULL")
    )
    comment_text: Mapped[str] = mapped_column(Text, nullable=False)
    received_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    contact_person: Mapped[Optional[str]] = mapped_column(String(255))
    document_reference: Mapped[Optional[str]] = mapped_column(String(255))
    is_transferred_to_summary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ExpertComment(Base):
    """Замечания экспертизы (3.2.4). Источник замечаний типа 'expert'."""
    __tablename__ = "expert_comments"

    expert_comment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    section_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("project_sections.section_id", ondelete="SET NULL")
    )
    comment_text: Mapped[str] = mapped_column(Text, nullable=False)
    received_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    deadline_date: Mapped[Optional[date]] = mapped_column(Date)
    expert_organization: Mapped[Optional[str]] = mapped_column(String(500))
    expertise_number: Mapped[Optional[str]] = mapped_column(String(100))
    status: Mapped[Optional[str]] = mapped_column(String(50))
    is_transferred_to_summary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
