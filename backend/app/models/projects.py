"""
Центральная таблица projects (3.3.5).

Цитата ВКР:
"Центральной таблицей базы данных является таблица projects, содержащая
сведения о проектах организации. В ней хранятся идентификатор проекта,
наименование объекта, заказчик, сроки проектирования и текущий статус
проекта. Таблица projects связывает между собой техническое задание,
календарный план, ведомость проектных решений и замечания по проектной
документации."
"""
from datetime import datetime, date
from typing import Optional, List

from sqlalchemy import String, Integer, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Project(Base):
    """Сведения о проектах организации (центральная таблица 3.3.5)."""
    __tablename__ = "projects"

    project_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_name: Mapped[str] = mapped_column(String(500), nullable=False)  # поле документов (3.3.6.1)
    object_name: Mapped[Optional[str]] = mapped_column(String(500))         # наименование объекта

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.customer_id", ondelete="RESTRICT"), nullable=False
    )

    design_start_date: Mapped[Optional[date]] = mapped_column(Date)
    design_end_date: Mapped[Optional[date]] = mapped_column(Date)

    project_status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)
    # draft / in_progress / on_approval / completed / suspended

    chief_engineer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="SET NULL")
    )  # ГИП (см. формы Г.1-Г.4)
    project_manager_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="SET NULL")
    )  # Руководитель проекта (см. формы Г.1-Г.4)

    description: Mapped[Optional[str]] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    customer: Mapped["Customer"] = relationship(back_populates="projects")  # noqa: F821
    chief_engineer: Mapped[Optional["Employee"]] = relationship(  # noqa: F821
        "Employee", foreign_keys=[chief_engineer_id]
    )
    project_manager: Mapped[Optional["Employee"]] = relationship(  # noqa: F821
        "Employee", foreign_keys=[project_manager_id]
    )

    technical_tasks: Mapped[List["TechnicalTask"]] = relationship(  # noqa: F821
        back_populates="project", cascade="all, delete-orphan"
    )
    schedules: Mapped[List["ProjectSchedule"]] = relationship(  # noqa: F821
        back_populates="project", cascade="all, delete-orphan"
    )
    decisions: Mapped[List["ProjectDecision"]] = relationship(  # noqa: F821
        back_populates="project", cascade="all, delete-orphan"
    )
    comments: Mapped[List["ProjectComment"]] = relationship(  # noqa: F821
        back_populates="project", cascade="all, delete-orphan"
    )
