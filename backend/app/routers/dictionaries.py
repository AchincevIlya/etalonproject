"""
Роутеры для 10 справочников из раздела 3.3.5 ВКР.

Доступ:
- GET (чтение)            - любой авторизованный пользователь
- POST / PATCH / DELETE   - только администратор

Справочники:
- customers
- departments
- employees
- project_sections
- section_dependencies
- document_statuses
- comment_statuses
- normative_documents
- work_types
- work_statuses
"""
from typing import Optional, Type

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.auth.dependencies import get_current_user, require_admin

from app.models.dictionaries import (
    Customer, Department, Employee,
    ProjectSection, SectionDependency,
    DocumentStatus, CommentStatus,
    NormativeDocument, WorkType, WorkStatus,
)
from app.schemas.dictionaries import (
    CustomerCreate, CustomerUpdate, CustomerRead,
    DepartmentCreate, DepartmentUpdate, DepartmentRead,
    EmployeeCreate, EmployeeUpdate, EmployeeRead,
    ProjectSectionCreate, ProjectSectionUpdate, ProjectSectionRead,
    SectionDependencyCreate, SectionDependencyRead,
    DocumentStatusCreate, DocumentStatusRead,
    CommentStatusCreate, CommentStatusRead,
    NormativeDocumentCreate, NormativeDocumentRead,
    WorkTypeCreate, WorkTypeRead,
    WorkStatusCreate, WorkStatusRead,
)
from app.schemas.base import PaginatedResponse, MessageResponse
from app.services.base_crud import CRUDService


# =========================================================================
# Внутренняя фабрика endpoint'ов справочника
# =========================================================================

def _make_dict_router(
    *,
    prefix: str,
    tag: str,
    model: Type,
    pk_attr: str,
    read_schema: Type,
    create_schema: Type,
    update_schema: Optional[Type],
    search_fields: tuple[str, ...] = (),
    default_order_by: Optional[str] = None,
    eager_loads: tuple = (),
) -> APIRouter:
    """
    Сконструировать роутер для справочника с CRUD-операциями.

    Если update_schema=None — используется тот же класс что и create_schema
    (но через model_dump(exclude_unset=True) — поведение PATCH сохраняется).
    """
    router = APIRouter(prefix=prefix, tags=[tag])
    crud = CRUDService(
        model=model,
        pk_attr=pk_attr,
        search_fields=search_fields,
        default_order_by=default_order_by or pk_attr,
    )

    upd_schema = update_schema or create_schema

    @router.get(
        "/",
        response_model=PaginatedResponse[read_schema],
        summary=f"{tag}: список",
        dependencies=[Depends(get_current_user)],
    )
    def list_items(
        page: int = 1,
        page_size: int = 50,
        search: Optional[str] = None,
        db: Session = Depends(get_db),
    ):
        # Если есть eager_loads — применяем
        if eager_loads:
            q = db.query(model)
            for opt in eager_loads:
                q = q.options(joinedload(opt))
            if search and search_fields:
                from sqlalchemy import or_
                like = f"%{search.strip()}%"
                q = q.filter(or_(*[getattr(model, f).ilike(like) for f in search_fields]))
            total = q.count()
            order_col = getattr(model, default_order_by or pk_attr)
            items = q.order_by(order_col).offset((page - 1) * page_size).limit(page_size).all()
        else:
            items, total = crud.list(db, page=page, page_size=page_size, search=search)
        return PaginatedResponse[read_schema](
            items=[read_schema.model_validate(i) for i in items],
            total=total, page=page, page_size=page_size,
        )

    @router.get(
        "/{item_id}",
        response_model=read_schema,
        summary=f"{tag}: получить",
        dependencies=[Depends(get_current_user)],
    )
    def get_item(item_id: int, db: Session = Depends(get_db)):
        if eager_loads:
            q = db.query(model)
            for opt in eager_loads:
                q = q.options(joinedload(opt))
            obj = q.filter(getattr(model, pk_attr) == item_id).one_or_none()
            if obj is None:
                from fastapi import HTTPException
                raise HTTPException(404, f"{model.__name__} с id={item_id} не найден")
            return read_schema.model_validate(obj)
        obj = crud.get_or_404(db, item_id)
        return read_schema.model_validate(obj)

    @router.post(
        "/",
        response_model=read_schema,
        status_code=status.HTTP_201_CREATED,
        summary=f"{tag}: создать (admin)",
        dependencies=[Depends(require_admin)],
    )
    def create_item(payload: create_schema, db: Session = Depends(get_db)):
        obj = crud.create(db, payload)
        return read_schema.model_validate(obj)

    @router.patch(
        "/{item_id}",
        response_model=read_schema,
        summary=f"{tag}: обновить (admin)",
        dependencies=[Depends(require_admin)],
    )
    def update_item(item_id: int, payload: upd_schema, db: Session = Depends(get_db)):
        obj = crud.update(db, item_id, payload)
        return read_schema.model_validate(obj)

    @router.delete(
        "/{item_id}",
        response_model=MessageResponse,
        summary=f"{tag}: удалить (admin)",
        dependencies=[Depends(require_admin)],
    )
    def delete_item(item_id: int, db: Session = Depends(get_db)):
        crud.delete(db, item_id)
        return MessageResponse(message=f"{model.__name__} удалён")

    return router


# =========================================================================
# Конкретные роутеры справочников
# =========================================================================

customers_router = _make_dict_router(
    prefix="/customers", tag="customers",
    model=Customer, pk_attr="customer_id",
    read_schema=CustomerRead, create_schema=CustomerCreate, update_schema=CustomerUpdate,
    search_fields=("customer_name", "contact_person", "inn"),
    default_order_by="customer_name",
)

departments_router = _make_dict_router(
    prefix="/departments", tag="departments",
    model=Department, pk_attr="department_id",
    read_schema=DepartmentRead, create_schema=DepartmentCreate, update_schema=DepartmentUpdate,
    search_fields=("department_name", "department_code"),
    default_order_by="department_name",
)

employees_router = _make_dict_router(
    prefix="/employees", tag="employees",
    model=Employee, pk_attr="employee_id",
    read_schema=EmployeeRead, create_schema=EmployeeCreate, update_schema=EmployeeUpdate,
    search_fields=("full_name", "position", "project_role"),
    default_order_by="full_name",
    eager_loads=(Employee.department,),
)

project_sections_router = _make_dict_router(
    prefix="/project-sections", tag="project_sections",
    model=ProjectSection, pk_attr="section_id",
    read_schema=ProjectSectionRead, create_schema=ProjectSectionCreate,
    update_schema=ProjectSectionUpdate,
    search_fields=("section_code", "section_name"),
    default_order_by="section_code",
)

section_dependencies_router = _make_dict_router(
    prefix="/section-dependencies", tag="section_dependencies",
    model=SectionDependency, pk_attr="dependency_id",
    read_schema=SectionDependencyRead,
    create_schema=SectionDependencyCreate,
    update_schema=None,  # update не предусмотрен — только пересоздание
    default_order_by="dependency_id",
)

document_statuses_router = _make_dict_router(
    prefix="/document-statuses", tag="document_statuses",
    model=DocumentStatus, pk_attr="status_id",
    read_schema=DocumentStatusRead, create_schema=DocumentStatusCreate,
    update_schema=None,
    search_fields=("status_code", "status_name"),
    default_order_by="sort_order",
)

comment_statuses_router = _make_dict_router(
    prefix="/comment-statuses", tag="comment_statuses",
    model=CommentStatus, pk_attr="status_id",
    read_schema=CommentStatusRead, create_schema=CommentStatusCreate,
    update_schema=None,
    search_fields=("status_code", "status_name"),
    default_order_by="sort_order",
)

normative_documents_router = _make_dict_router(
    prefix="/normative-documents", tag="normative_documents",
    model=NormativeDocument, pk_attr="norm_id",
    read_schema=NormativeDocumentRead, create_schema=NormativeDocumentCreate,
    update_schema=None,
    search_fields=("norm_code", "norm_name"),
    default_order_by="norm_code",
)

work_types_router = _make_dict_router(
    prefix="/work-types", tag="work_types",
    model=WorkType, pk_attr="work_type_id",
    read_schema=WorkTypeRead, create_schema=WorkTypeCreate,
    update_schema=None,
    search_fields=("work_type_name",),
    default_order_by="work_type_name",
)

work_statuses_router = _make_dict_router(
    prefix="/work-statuses", tag="work_statuses",
    model=WorkStatus, pk_attr="status_id",
    read_schema=WorkStatusRead, create_schema=WorkStatusCreate,
    update_schema=None,
    search_fields=("status_code", "status_name"),
    default_order_by="sort_order",
)


# Список всех роутеров справочников для удобной регистрации в main.py
all_dictionary_routers = [
    customers_router,
    departments_router,
    employees_router,
    project_sections_router,
    section_dependencies_router,
    document_statuses_router,
    comment_statuses_router,
    normative_documents_router,
    work_types_router,
    work_statuses_router,
]
