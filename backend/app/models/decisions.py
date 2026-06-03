"""
Таблица project_decisions - Ведомость проектных решений (задача 3.2.3).

Соответствие полей (3.3.6.3):
  Проектный раздел           -> project_sections.section_name
  Проектное решение          -> project_decisions.decision_text
  Ответственный исполнитель  -> employees.full_name
  Статус согласования        -> document_statuses.status_name (FK approval_status)
  Примечание                 -> project_decisions.notes

Доп. поле approval_date добавлено для соответствия макету Г.3 (колонка "Дата согласования").
"""
from datetime import datetime, date
from typing import Optional

from sqlalchemy import Integer, DateTime, Date, ForeignKey, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ProjectDecision(Base):
    """Строка ведомости проектных решений (задача 3.2.3)."""
    __tablename__ = "project_decisions"

    decision_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    section_id: Mapped[int] = mapped_column(
        ForeignKey("project_sections.section_id", ondelete="RESTRICT"), nullable=False
    )
    employee_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="SET NULL")
    )
    # FK на document_statuses (3.3.6.3 -> document_statuses.status_name)
    approval_status: Mapped[Optional[int]] = mapped_column(
        ForeignKey("document_statuses.status_id", ondelete="SET NULL")
    )

    decision_text: Mapped[str] = mapped_column(Text, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    approval_date: Mapped[Optional[date]] = mapped_column(Date)  # макет Г.3

    meets_requirements: Mapped[Optional[bool]] = mapped_column(Boolean)  # отметка о соответствии ТЗ (3.2.3)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    project: Mapped["Project"] = relationship(back_populates="decisions")  # noqa: F821
    section: Mapped["ProjectSection"] = relationship()  # noqa: F821
    employee: Mapped[Optional["Employee"]] = relationship()  # noqa: F821
    status: Mapped[Optional["DocumentStatus"]] = relationship(  # noqa: F821
        "DocumentStatus", foreign_keys=[approval_status]
    )
