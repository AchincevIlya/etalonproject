"""
Таблица project_comments - Сводная ведомость устранения замечаний (задача 3.2.4).

Соответствие полей (3.3.6.4):
  Источник замечания         -> project_comments.comment_source
  Описание замечания         -> project_comments.comment_text
  Ответственный исполнитель  -> employees.full_name
  Срок устранения            -> project_comments.deadline_date
  Статус устранения          -> comment_statuses.status_name
  Дата закрытия замечания    -> project_comments.close_date

Цитата ВКР (3.3.5):
"В таблицу project_comments поступают данные из таблиц document_check_results,
customer_comments и expert_comments."
"""
from datetime import datetime, date
from typing import Optional

from sqlalchemy import String, Integer, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ProjectComment(Base):
    """Строка сводной ведомости устранения замечаний (задача 3.2.4)."""
    __tablename__ = "project_comments"

    comment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    section_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("project_sections.section_id", ondelete="SET NULL")
    )
    decision_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("project_decisions.decision_id", ondelete="SET NULL")
    )
    employee_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="SET NULL")
    )
    status_id: Mapped[int] = mapped_column(
        ForeignKey("comment_statuses.status_id", ondelete="RESTRICT"), nullable=False
    )

    # internal_check / customer / expert
    comment_source: Mapped[str] = mapped_column(String(100), nullable=False)

    comment_text: Mapped[str] = mapped_column(Text, nullable=False)
    deadline_date: Mapped[Optional[date]] = mapped_column(Date)
    close_date: Mapped[Optional[date]] = mapped_column(Date)

    # Ссылки на таблицы-источники
    source_check_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("document_check_results.check_id", ondelete="SET NULL")
    )
    source_customer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("customer_comments.customer_comment_id", ondelete="SET NULL")
    )
    source_expert_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("expert_comments.expert_comment_id", ondelete="SET NULL")
    )

    received_date: Mapped[Optional[date]] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    project: Mapped["Project"] = relationship(back_populates="comments")  # noqa: F821
    section: Mapped[Optional["ProjectSection"]] = relationship()  # noqa: F821
    decision: Mapped[Optional["ProjectDecision"]] = relationship()  # noqa: F821
    employee: Mapped[Optional["Employee"]] = relationship()  # noqa: F821
    status: Mapped["CommentStatus"] = relationship()  # noqa: F821
