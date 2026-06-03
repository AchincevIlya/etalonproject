"""
Роутеры для 11 таблиц входной информации из раздела 3.3.5 ВКР.

Эти таблицы хранят исходные данные для формирования документов:
- customer_requirements      (для ТЗ, 3.2.1)
- urban_development_plans    (для ТЗ, 3.2.1)
- technical_conditions       (для ТЗ, 3.2.1)
- architectural_concepts     (для ТЗ, 3.2.1)
- object_initial_data        (для ТЗ, 3.2.1)
- project_deadlines          (для ТЗ, 3.2.1)
- employee_workloads         (для календарного плана, 3.2.2)
- normative_work_durations   (для календарного плана, 3.2.2)
- document_check_results     (источник замечаний internal_check, 3.2.4)
- customer_comments          (источник замечаний customer, 3.2.4)
- expert_comments            (источник замечаний expert, 3.2.4)

Доступ:
- GET                  — любой авторизованный
- POST/PATCH/DELETE    — admin или gip_employee
"""
from typing import Optional, Type

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.auth.dependencies import get_current_user, require_gip_or_admin, require_gip_or_lead
from app.schemas.base import PaginatedResponse, MessageResponse

from app.models.input_data import (
    CustomerRequirement, UrbanDevelopmentPlan, TechnicalCondition,
    ArchitecturalConcept, ObjectInitialData, ProjectDeadline,
    EmployeeWorkload, NormativeWorkDuration,
    DocumentCheckResult, CustomerComment, ExpertComment,
)
from app.schemas.input_data import (
    CustomerRequirementCreate, CustomerRequirementRead,
    UrbanDevelopmentPlanCreate, UrbanDevelopmentPlanRead,
    TechnicalConditionCreate, TechnicalConditionRead,
    ArchitecturalConceptCreate, ArchitecturalConceptRead,
    ObjectInitialDataCreate, ObjectInitialDataRead,
    ProjectDeadlineCreate, ProjectDeadlineRead,
    EmployeeWorkloadCreate, EmployeeWorkloadRead,
    NormativeWorkDurationCreate, NormativeWorkDurationRead,
    DocumentCheckResultCreate, DocumentCheckResultRead,
    CustomerCommentCreate, CustomerCommentRead,
    ExpertCommentCreate, ExpertCommentRead,
)


def _make_input_router(
    *,
    prefix: str,
    tag: str,
    model: Type,
    pk_attr: str,
    read_schema: Type,
    create_schema: Type,
    project_filter: bool = True,
) -> APIRouter:
    """
    Фабрика роутера для таблицы входной информации.

    project_filter=True добавляет query-параметр ?project_id= в список
    (для таблиц, у которых есть project_id).
    """
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.get(
        "/",
        response_model=PaginatedResponse[read_schema],
        summary=f"{tag}: список",
        dependencies=[Depends(require_gip_or_lead)],
    )
    def list_items(
        page: int = 1,
        page_size: int = 100,
        project_id: Optional[int] = None,
        db: Session = Depends(get_db),
    ):
        q = db.query(model)
        if project_filter and project_id is not None and hasattr(model, "project_id"):
            q = q.filter(model.project_id == project_id)
        total = q.count()
        items = (
            q.order_by(getattr(model, pk_attr))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return PaginatedResponse[read_schema](
            items=[read_schema.model_validate(i) for i in items],
            total=total, page=page, page_size=page_size,
        )

    @router.get(
        "/{item_id}",
        response_model=read_schema,
        summary=f"{tag}: получить",
        dependencies=[Depends(require_gip_or_lead)],
    )
    def get_item(item_id: int, db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if obj is None:
            raise HTTPException(404, f"{model.__name__} id={item_id} не найден")
        return read_schema.model_validate(obj)

    @router.post(
        "/",
        response_model=read_schema,
        status_code=status.HTTP_201_CREATED,
        summary=f"{tag}: создать",
        dependencies=[Depends(require_gip_or_admin)],
    )
    def create_item(payload: create_schema, db: Session = Depends(get_db)):
        obj = model(**payload.model_dump(exclude_unset=True))
        db.add(obj)
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            raise HTTPException(409, str(e.orig)[:200])
        db.refresh(obj)
        return read_schema.model_validate(obj)

    @router.patch(
        "/{item_id}",
        response_model=read_schema,
        summary=f"{tag}: обновить",
        dependencies=[Depends(require_gip_or_admin)],
    )
    def update_item(item_id: int, payload: create_schema, db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if obj is None:
            raise HTTPException(404, f"{model.__name__} id={item_id} не найден")
        # exclude_unset работает и для Create-схемы — PATCH-семантика сохраняется
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(obj, k, v)
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            raise HTTPException(409, str(e.orig)[:200])
        db.refresh(obj)
        return read_schema.model_validate(obj)

    @router.delete(
        "/{item_id}",
        response_model=MessageResponse,
        summary=f"{tag}: удалить",
        dependencies=[Depends(require_gip_or_admin)],
    )
    def delete_item(item_id: int, db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if obj is None:
            raise HTTPException(404, f"{model.__name__} id={item_id} не найден")
        db.delete(obj)
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            raise HTTPException(409, f"На запись ссылаются другие данные: {str(e.orig)[:150]}")
        return MessageResponse(message=f"{model.__name__} id={item_id} удалён")

    return router


# =========================================================================
# Конкретные роутеры
# =========================================================================

customer_requirements_router = _make_input_router(
    prefix="/customer-requirements", tag="customer_requirements",
    model=CustomerRequirement, pk_attr="requirement_id",
    read_schema=CustomerRequirementRead, create_schema=CustomerRequirementCreate,
)

urban_development_plans_router = _make_input_router(
    prefix="/urban-development-plans", tag="urban_development_plans",
    model=UrbanDevelopmentPlan, pk_attr="plan_id",
    read_schema=UrbanDevelopmentPlanRead, create_schema=UrbanDevelopmentPlanCreate,
)

technical_conditions_router = _make_input_router(
    prefix="/technical-conditions", tag="technical_conditions",
    model=TechnicalCondition, pk_attr="condition_id",
    read_schema=TechnicalConditionRead, create_schema=TechnicalConditionCreate,
)

architectural_concepts_router = _make_input_router(
    prefix="/architectural-concepts", tag="architectural_concepts",
    model=ArchitecturalConcept, pk_attr="concept_id",
    read_schema=ArchitecturalConceptRead, create_schema=ArchitecturalConceptCreate,
)

object_initial_data_router = _make_input_router(
    prefix="/object-initial-data", tag="object_initial_data",
    model=ObjectInitialData, pk_attr="data_id",
    read_schema=ObjectInitialDataRead, create_schema=ObjectInitialDataCreate,
)

project_deadlines_router = _make_input_router(
    prefix="/project-deadlines", tag="project_deadlines",
    model=ProjectDeadline, pk_attr="deadline_id",
    read_schema=ProjectDeadlineRead, create_schema=ProjectDeadlineCreate,
)

employee_workloads_router = _make_input_router(
    prefix="/employee-workloads", tag="employee_workloads",
    model=EmployeeWorkload, pk_attr="workload_id",
    read_schema=EmployeeWorkloadRead, create_schema=EmployeeWorkloadCreate,
    project_filter=False,  # у workloads нет project_id
)

normative_work_durations_router = _make_input_router(
    prefix="/normative-work-durations", tag="normative_work_durations",
    model=NormativeWorkDuration, pk_attr="duration_id",
    read_schema=NormativeWorkDurationRead, create_schema=NormativeWorkDurationCreate,
    project_filter=False,  # у norm durations нет project_id
)

document_check_results_router = _make_input_router(
    prefix="/document-check-results", tag="document_check_results",
    model=DocumentCheckResult, pk_attr="check_id",
    read_schema=DocumentCheckResultRead, create_schema=DocumentCheckResultCreate,
)

customer_comments_router = _make_input_router(
    prefix="/customer-comments", tag="customer_comments",
    model=CustomerComment, pk_attr="customer_comment_id",
    read_schema=CustomerCommentRead, create_schema=CustomerCommentCreate,
)

expert_comments_router = _make_input_router(
    prefix="/expert-comments", tag="expert_comments",
    model=ExpertComment, pk_attr="expert_comment_id",
    read_schema=ExpertCommentRead, create_schema=ExpertCommentCreate,
)


# Список всех роутеров входной информации
all_input_data_routers = [
    customer_requirements_router,
    urban_development_plans_router,
    technical_conditions_router,
    architectural_concepts_router,
    object_initial_data_router,
    project_deadlines_router,
    employee_workloads_router,
    normative_work_durations_router,
    document_check_results_router,
    customer_comments_router,
    expert_comments_router,
]
