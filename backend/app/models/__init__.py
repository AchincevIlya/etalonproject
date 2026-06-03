"""
Пакет моделей подсистемы управления проектированием.

Импорт всех ORM-классов для регистрации в Base.metadata.
Критично для Alembic, seed-скриптов и FastAPI.
"""
from app.models.auth import Role, User, UserSession, AuthLog

from app.models.dictionaries import (
    Customer,
    Department,
    Employee,
    ProjectSection,
    SectionDependency,
    DocumentStatus,
    CommentStatus,
    NormativeDocument,
    WorkType,
    WorkStatus,
)

from app.models.projects import Project
from app.models.technical_tasks import TechnicalTask
from app.models.schedules import ProjectSchedule
from app.models.decisions import ProjectDecision
from app.models.comments import ProjectComment

from app.models.input_data import (
    CustomerRequirement,
    UrbanDevelopmentPlan,
    TechnicalCondition,
    ArchitecturalConcept,
    ObjectInitialData,
    ProjectDeadline,
    EmployeeWorkload,
    NormativeWorkDuration,
    DocumentCheckResult,
    CustomerComment,
    ExpertComment,
)

__all__ = [
    "Role", "User", "UserSession", "AuthLog",
    "Customer", "Department", "Employee",
    "ProjectSection", "SectionDependency",
    "DocumentStatus", "CommentStatus",
    "NormativeDocument", "WorkType", "WorkStatus",
    "Project",
    "TechnicalTask", "ProjectSchedule", "ProjectDecision", "ProjectComment",
    "CustomerRequirement", "UrbanDevelopmentPlan", "TechnicalCondition",
    "ArchitecturalConcept", "ObjectInitialData", "ProjectDeadline",
    "EmployeeWorkload", "NormativeWorkDuration",
    "DocumentCheckResult", "CustomerComment", "ExpertComment",
]
