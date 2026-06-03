"""
Пакет Pydantic-схем подсистемы управления проектированием.
Реэкспорт для удобных импортов вида:
    from app.schemas import ProjectCreate, TechnicalTaskPrintForm, ...
"""

# --- Базовые ---
from app.schemas.base import (
    ORMModel,
    APIModel,
    PaginatedResponse,
    MessageResponse,
)

# --- Auth ---
from app.schemas.auth import (
    RoleRead,
    UserBase, UserCreate, UserUpdate, UserRead,
    LoginRequest, TokenResponse, UserMe,
    AuthLogRead,
)

# --- Справочники ---
from app.schemas.dictionaries import (
    CustomerBase, CustomerCreate, CustomerUpdate, CustomerRead,
    DepartmentBase, DepartmentCreate, DepartmentUpdate, DepartmentRead,
    EmployeeBase, EmployeeCreate, EmployeeUpdate, EmployeeRead,
    ProjectSectionBase, ProjectSectionCreate, ProjectSectionUpdate, ProjectSectionRead,
    SectionDependencyBase, SectionDependencyCreate, SectionDependencyRead,
    DocumentStatusBase, DocumentStatusCreate, DocumentStatusRead,
    CommentStatusBase, CommentStatusCreate, CommentStatusRead,
    NormativeDocumentBase, NormativeDocumentCreate, NormativeDocumentRead,
    WorkTypeBase, WorkTypeCreate, WorkTypeRead,
    WorkStatusBase, WorkStatusCreate, WorkStatusRead,
)

# --- Projects ---
from app.schemas.projects import (
    ProjectBase, ProjectCreate, ProjectUpdate, ProjectRead, ProjectReadDetailed,
)

# --- Technical tasks (3.2.1) + Г.1 ---
from app.schemas.technical_tasks import (
    TechnicalTaskBase, TechnicalTaskCreate, TechnicalTaskUpdate, TechnicalTaskRead,
    TechnicalTaskPrintForm,
)

# --- Schedules (3.2.2) + Г.2 + PuLP ---
from app.schemas.schedules import (
    ProjectScheduleBase, ProjectScheduleCreate, ProjectScheduleUpdate, ProjectScheduleRead,
    ScheduleRowOut, SchedulePrintForm,
    ScheduleOptimizeRequest, OptimizedRow, ScheduleOptimizeResponse,
)

# --- Decisions (3.2.3) + Г.3 ---
from app.schemas.decisions import (
    ProjectDecisionBase, ProjectDecisionCreate, ProjectDecisionUpdate, ProjectDecisionRead,
    DecisionRowOut, DecisionPrintForm,
)

# --- Comments (3.2.4) + Г.4 ---
from app.schemas.comments import (
    CommentSource,
    ProjectCommentBase, ProjectCommentCreate, ProjectCommentUpdate, ProjectCommentRead,
    CommentRowOut, CommentPrintForm,
    TransferCommentsRequest, TransferCommentsResponse,
)

# --- Input data ---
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

__all__ = [
    # base
    "ORMModel", "APIModel", "PaginatedResponse", "MessageResponse",
    # auth
    "RoleRead",
    "UserBase", "UserCreate", "UserUpdate", "UserRead",
    "LoginRequest", "TokenResponse", "UserMe",
    "AuthLogRead",
    # dictionaries
    "CustomerBase", "CustomerCreate", "CustomerUpdate", "CustomerRead",
    "DepartmentBase", "DepartmentCreate", "DepartmentUpdate", "DepartmentRead",
    "EmployeeBase", "EmployeeCreate", "EmployeeUpdate", "EmployeeRead",
    "ProjectSectionBase", "ProjectSectionCreate", "ProjectSectionUpdate", "ProjectSectionRead",
    "SectionDependencyBase", "SectionDependencyCreate", "SectionDependencyRead",
    "DocumentStatusBase", "DocumentStatusCreate", "DocumentStatusRead",
    "CommentStatusBase", "CommentStatusCreate", "CommentStatusRead",
    "NormativeDocumentBase", "NormativeDocumentCreate", "NormativeDocumentRead",
    "WorkTypeBase", "WorkTypeCreate", "WorkTypeRead",
    "WorkStatusBase", "WorkStatusCreate", "WorkStatusRead",
    # projects
    "ProjectBase", "ProjectCreate", "ProjectUpdate", "ProjectRead", "ProjectReadDetailed",
    # technical tasks
    "TechnicalTaskBase", "TechnicalTaskCreate", "TechnicalTaskUpdate", "TechnicalTaskRead",
    "TechnicalTaskPrintForm",
    # schedules
    "ProjectScheduleBase", "ProjectScheduleCreate", "ProjectScheduleUpdate", "ProjectScheduleRead",
    "ScheduleRowOut", "SchedulePrintForm",
    "ScheduleOptimizeRequest", "OptimizedRow", "ScheduleOptimizeResponse",
    # decisions
    "ProjectDecisionBase", "ProjectDecisionCreate", "ProjectDecisionUpdate", "ProjectDecisionRead",
    "DecisionRowOut", "DecisionPrintForm",
    # comments
    "CommentSource",
    "ProjectCommentBase", "ProjectCommentCreate", "ProjectCommentUpdate", "ProjectCommentRead",
    "CommentRowOut", "CommentPrintForm",
    "TransferCommentsRequest", "TransferCommentsResponse",
    # input data
    "CustomerRequirementCreate", "CustomerRequirementRead",
    "UrbanDevelopmentPlanCreate", "UrbanDevelopmentPlanRead",
    "TechnicalConditionCreate", "TechnicalConditionRead",
    "ArchitecturalConceptCreate", "ArchitecturalConceptRead",
    "ObjectInitialDataCreate", "ObjectInitialDataRead",
    "ProjectDeadlineCreate", "ProjectDeadlineRead",
    "EmployeeWorkloadCreate", "EmployeeWorkloadRead",
    "NormativeWorkDurationCreate", "NormativeWorkDurationRead",
    "DocumentCheckResultCreate", "DocumentCheckResultRead",
    "CustomerCommentCreate", "CustomerCommentRead",
    "ExpertCommentCreate", "ExpertCommentRead",
]
