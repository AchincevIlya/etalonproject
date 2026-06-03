"""
Сервис для работы с проектами.
Содержит вспомогательные запросы, используемые при формировании выходных форм Г.1-Г.4.
"""
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from app.models import Project


# Допустимые значения project_status
PROJECT_STATUSES = {"draft", "in_progress", "on_approval", "completed", "suspended"}


def get_project_or_404(db: Session, project_id: int) -> Project:
    """Получить проект с подгрузкой customer + chief_engineer + project_manager."""
    proj = (
        db.query(Project)
        .options(
            joinedload(Project.customer),
            joinedload(Project.chief_engineer),
            joinedload(Project.project_manager),
        )
        .filter(Project.project_id == project_id)
        .one_or_none()
    )
    if proj is None:
        raise HTTPException(status_code=404, detail=f"Проект id={project_id} не найден")
    return proj


def get_project_header(db: Session, project_id: int) -> dict:
    """
    Заголовок проекта (поля, общие для всех 4 печатных форм):
        project_name, customer_name, ФИО ГИП, ФИО Руководителя проекта,
        даты проектирования.
    """
    proj = get_project_or_404(db, project_id)
    return {
        "project_id": proj.project_id,
        "project_name": proj.project_name,
        "customer_name": proj.customer.customer_name if proj.customer else "",
        "chief_engineer_name": proj.chief_engineer.full_name if proj.chief_engineer else None,
        "project_manager_name": proj.project_manager.full_name if proj.project_manager else None,
        "design_start_date": proj.design_start_date,
        "design_end_date": proj.design_end_date,
    }
