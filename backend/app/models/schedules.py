"""
Таблица project_schedules - Календарный план проектных работ (задача 3.2.2).

Соответствие полей (3.3.6.2):
  Проектный раздел           -> project_sections.section_name
  Ответственный исполнитель  -> employees.full_name
  Дата начала работ          -> project_schedules.start_date
  Дата окончания работ       -> project_schedules.end_date
  Длительность выполнения    -> project_schedules.duration_days
  Статус выполнения          -> work_statuses.status_name

SQL из 3.3.7 (для эндпойнта формирования календарного плана):
  SELECT ps.section_name, e.full_name, s.start_date, s.end_date,
         s.duration_days, ws.status_name
  FROM project_schedules s
  JOIN project_sections ps ON s.section_id = ps.section_id
  JOIN employees e ON s.employee_id = e.employee_id
  JOIN work_statuses ws ON s.status_id = ws.status_id
  WHERE s.project_id = :project_id
  ORDER BY s.start_date;
"""
from datetime import datetime, date
from typing import Optional

from sqlalchemy import Integer, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ProjectSchedule(Base):
    """Строка календарного плана проектных работ (задача 3.2.2)."""
    __tablename__ = "project_schedules"

    schedule_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    technical_task_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("technical_tasks.technical_task_id", ondelete="SET NULL")
    )
    section_id: Mapped[int] = mapped_column(
        ForeignKey("project_sections.section_id", ondelete="RESTRICT"), nullable=False
    )
    employee_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="SET NULL")
    )
    work_type_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("work_types.work_type_id", ondelete="SET NULL")
    )
    status_id: Mapped[int] = mapped_column(
        ForeignKey("work_statuses.status_id", ondelete="RESTRICT"), nullable=False
    )

    # Реквизиты строки КП (3.3.6.2 + параметры мат. модели 3.2.2)
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    duration_days: Mapped[Optional[int]] = mapped_column(Integer)

    control_deadline: Mapped[Optional[date]] = mapped_column(Date)  # D_i (3.2.2)
    priority: Mapped[Optional[int]] = mapped_column(Integer, default=1)  # w_i (3.2.2)
    delay_days: Mapped[Optional[int]] = mapped_column(Integer, default=0)  # z_i (3.2.2)

    notes: Mapped[Optional[str]] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    project: Mapped["Project"] = relationship(back_populates="schedules")  # noqa: F821
    technical_task: Mapped[Optional["TechnicalTask"]] = relationship()  # noqa: F821
    section: Mapped["ProjectSection"] = relationship()  # noqa: F821
    employee: Mapped[Optional["Employee"]] = relationship()  # noqa: F821
    work_type: Mapped[Optional["WorkType"]] = relationship()  # noqa: F821
    status: Mapped["WorkStatus"] = relationship()  # noqa: F821
