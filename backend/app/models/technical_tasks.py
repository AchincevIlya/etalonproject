"""
Таблица technical_tasks - Техническое задание на проектирование (задача 3.2.1).

Соответствие полей (3.3.6.1 ВКР):
  Наименование проекта  -> projects.project_name
  Заказчик              -> customers.customer_name
  Срок проектирования   -> technical_tasks.design_deadline
  Основные параметры    -> technical_tasks.object_parameters
  Инженерные требования -> technical_tasks.engineering_requirements
  Особые условия        -> technical_tasks.special_conditions
"""
from datetime import datetime, date
from typing import Optional

from sqlalchemy import String, Integer, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class TechnicalTask(Base):
    """Техническое задание на проектирование (задача 3.2.1)."""
    __tablename__ = "technical_tasks"

    technical_task_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_number: Mapped[str] = mapped_column(String(50), nullable=False)  # "номер ТЗ" (3.2.1)
    task_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )

    # Реквизиты по 3.3.6.1
    design_deadline: Mapped[Optional[date]] = mapped_column(Date)
    object_parameters: Mapped[Optional[str]] = mapped_column(Text)
    engineering_requirements: Mapped[Optional[str]] = mapped_column(Text)
    special_conditions: Mapped[Optional[str]] = mapped_column(Text)

    status_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("document_statuses.status_id", ondelete="SET NULL")
    )
    created_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL")
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    project: Mapped["Project"] = relationship(back_populates="technical_tasks")  # noqa: F821
    status: Mapped[Optional["DocumentStatus"]] = relationship()  # noqa: F821
    created_by: Mapped[Optional["User"]] = relationship()  # noqa: F821
