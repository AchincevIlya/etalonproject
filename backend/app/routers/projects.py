"""
Роутер /projects - центральная сущность из 3.3.5.

Доступ:
- GET (чтение)        — все авторизованные
- POST/PATCH/DELETE   — admin или gip_employee
- PATCH /status       — admin или project_lead (смена статуса проекта)
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models import Project, User
from app.auth.dependencies import (
    get_current_user, require_gip_or_admin, require_lead_or_admin, require_gip_or_lead,
)
from app.schemas.projects import (
    ProjectCreate, ProjectUpdate, ProjectRead, ProjectReadDetailed,
)
from app.schemas.base import PaginatedResponse, MessageResponse
from app.services.project_service import PROJECT_STATUSES, get_project_or_404


router = APIRouter(prefix="/projects", tags=["projects"])


class StatusChangeRequest(BaseModel):
    new_status: str


# =========================================================================
# Чтение
# =========================================================================

@router.get(
    "/",
    response_model=PaginatedResponse[ProjectRead],
    summary="Список проектов",
    dependencies=[Depends(require_gip_or_lead)],
)
def list_projects(
    page: int = 1,
    page_size: int = 50,
    search: Optional[str] = None,
    project_status: Optional[str] = None,
    customer_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    """Постраничный список проектов с фильтрами."""
    q = db.query(Project)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((Project.project_name.ilike(like)) | (Project.object_name.ilike(like)))
    if project_status:
        q = q.filter(Project.project_status == project_status)
    if customer_id is not None:
        q = q.filter(Project.customer_id == customer_id)

    total = q.count()
    items = q.order_by(Project.project_id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse[ProjectRead](
        items=[ProjectRead.model_validate(p) for p in items],
        total=total, page=page, page_size=page_size,
    )


@router.get(
    "/{project_id}",
    response_model=ProjectReadDetailed,
    summary="Получить проект",
    dependencies=[Depends(require_gip_or_lead)],
)
def get_project(project_id: int, db: Session = Depends(get_db)):
    proj = get_project_or_404(db, project_id)
    return ProjectReadDetailed.model_validate(proj)


# =========================================================================
# Запись
# =========================================================================

@router.post(
    "/",
    response_model=ProjectRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать проект",
    dependencies=[Depends(require_gip_or_admin)],
)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    if payload.project_status not in PROJECT_STATUSES:
        raise HTTPException(
            status_code=422,
            detail=f"project_status должен быть одним из: {sorted(PROJECT_STATUSES)}",
        )
    obj = Project(**payload.model_dump(exclude_unset=True))
    db.add(obj)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, f"Нарушение целостности: {str(e.orig)[:200]}")
    db.refresh(obj)
    return ProjectRead.model_validate(obj)


@router.patch(
    "/{project_id}",
    response_model=ProjectRead,
    summary="Обновить проект",
    dependencies=[Depends(require_gip_or_admin)],
)
def update_project(project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db)):
    proj = get_project_or_404(db, project_id)
    patch = payload.model_dump(exclude_unset=True)
    if "project_status" in patch and patch["project_status"] not in PROJECT_STATUSES:
        raise HTTPException(
            status_code=422,
            detail=f"project_status должен быть одним из: {sorted(PROJECT_STATUSES)}",
        )
    for k, v in patch.items():
        setattr(proj, k, v)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, f"Нарушение целостности: {str(e.orig)[:200]}")
    db.refresh(proj)
    return ProjectRead.model_validate(proj)


@router.patch(
    "/{project_id}/status",
    response_model=ProjectRead,
    summary="Сменить статус проекта (lead/admin)",
    dependencies=[Depends(require_lead_or_admin)],
)
def change_project_status(
    project_id: int,
    payload: StatusChangeRequest,
    db: Session = Depends(get_db),
):
    """Отдельный endpoint смены статуса — доступ только руководителю проекта или администратору."""
    if payload.new_status not in PROJECT_STATUSES:
        raise HTTPException(
            status_code=422,
            detail=f"new_status должен быть одним из: {sorted(PROJECT_STATUSES)}",
        )
    proj = get_project_or_404(db, project_id)
    proj.project_status = payload.new_status
    db.commit()
    db.refresh(proj)
    return ProjectRead.model_validate(proj)


@router.delete(
    "/{project_id}",
    response_model=MessageResponse,
    summary="Удалить проект",
    dependencies=[Depends(require_gip_or_admin)],
)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    proj = get_project_or_404(db, project_id)
    db.delete(proj)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, f"На проект ссылаются другие записи: {str(e.orig)[:200]}")
    return MessageResponse(message=f"Проект id={project_id} удалён")
