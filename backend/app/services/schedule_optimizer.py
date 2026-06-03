"""
Сервис оптимизации календарного плана проектных работ.

Реализует мат. модель из раздела 3.2.2 ВКР:

Целевая функция:
    Z = α·T + β·Σ z_i + γ·Σ w_i·z_i + δ·Z_F  →  min

Где:
    T   — общая длительность проекта (max(end_date - design_start_date))
    z_i — просрочка раздела i относительно D_i (control_deadline)
    w_i — приоритет раздела i
    Z_F — штраф за нарушение зависимостей (учитываем через ограничения, поэтому Z_F = 0
          при выполнении ограничений; добавляем явный штраф если ограничения
          нарушить нельзя)

Переменные:
    start_i ∈ [0, H]   — день начала раздела i (целое, от 0 до horizon_days)
    end_i   ∈ [0, H]   — день окончания раздела i
    z_i     ∈ [0, H]   — просрочка раздела i (целое)
    T       ∈ [0, H]   — общая длительность

Ограничения:
    end_i = start_i + d_i               для всех i (d_i — нормативная длительность)
    end_i ≤ T                           для всех i
    end_j ≤ start_i                     для всех (i,j) ∈ section_dependencies (j предшествует i)
    z_i ≥ end_i - D_i                   если D_i задано (просрочка относительно контр. срока)
    start_i ≥ a_i                       если у исполнителя задана дата доступности

Решатель: CBC (входит в pulp).
"""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

import pulp
from sqlalchemy.orm import Session, joinedload

from app.models import (
    ProjectSchedule,
    ProjectSection,
    SectionDependency,
    Employee,
    EmployeeWorkload,
    NormativeWorkDuration,
    WorkStatus,
    Project,
)
from app.schemas.schedules import (
    ScheduleOptimizeRequest, ScheduleOptimizeResponse, OptimizedRow,
)


@dataclass
class _Task:
    """Внутреннее представление задачи (строки календарного плана)."""
    schedule_id: Optional[int]
    section_id: int
    section_code: str
    section_name: str
    duration: int                   # d_i (дни)
    employee_id: Optional[int]
    employee_name: Optional[str]
    earliest_start: int = 0         # a_i — самая ранняя возможная дата (дни от horizon_start)
    deadline_day: Optional[int] = None  # D_i (дни от horizon_start) или None
    priority: int = 1               # w_i


def _date_to_day(d: date, horizon_start: date) -> int:
    """Преобразовать дату в номер дня от старта горизонта."""
    return max(0, (d - horizon_start).days)


def _day_to_date(day: int, horizon_start: date) -> date:
    """Преобразовать номер дня от старта горизонта в дату."""
    return horizon_start + timedelta(days=int(day))


def _collect_tasks(
    db: Session, project_id: int, horizon_start: date
) -> Tuple[List[_Task], Dict[int, int]]:
    """
    Собрать список задач (по одной на проектный раздел проекта).

    Источники данных:
    1) Существующие project_schedules для проекта (если есть)
    2) Иначе — все project_sections, для которых в normative_work_durations
       есть запись (берём первую попавшуюся длительность для секции)
    3) Если нет ни того, ни другого — задачи для проекта не создаются.

    Возвращает:
        (tasks, section_index_by_id) — список задач и словарь section_id -> индекс
    """
    schedules = (
        db.query(ProjectSchedule)
        .options(
            joinedload(ProjectSchedule.section),
            joinedload(ProjectSchedule.employee),
        )
        .filter(ProjectSchedule.project_id == project_id)
        .all()
    )

    tasks: List[_Task] = []

    if schedules:
        # Используем существующие строки расписания
        for s in schedules:
            duration = s.duration_days or (s.section.normative_duration_days if s.section else None) or 1
            # earliest_start из employee_workloads.available_from (a_k)
            earliest = 0
            if s.employee_id:
                wl = (
                    db.query(EmployeeWorkload)
                    .filter(EmployeeWorkload.employee_id == s.employee_id)
                    .order_by(EmployeeWorkload.workload_id.desc())
                    .first()
                )
                if wl and wl.available_from:
                    earliest = _date_to_day(wl.available_from, horizon_start)
            # control_deadline
            deadline_day = _date_to_day(s.control_deadline, horizon_start) if s.control_deadline else None
            tasks.append(_Task(
                schedule_id=s.schedule_id,
                section_id=s.section_id,
                section_code=s.section.section_code if s.section else f"sec{s.section_id}",
                section_name=s.section.section_name if s.section else "",
                duration=int(duration),
                employee_id=s.employee_id,
                employee_name=s.employee.full_name if s.employee else None,
                earliest_start=earliest,
                deadline_day=deadline_day,
                priority=s.priority or 1,
            ))
    else:
        # Из normative_work_durations + project_sections
        norms = db.query(NormativeWorkDuration).all()
        by_section: Dict[int, NormativeWorkDuration] = {}
        for n in norms:
            by_section.setdefault(n.section_id, n)
        for sec_id, n in by_section.items():
            sec = db.get(ProjectSection, sec_id)
            if sec is None:
                continue
            tasks.append(_Task(
                schedule_id=None,
                section_id=sec.section_id,
                section_code=sec.section_code,
                section_name=sec.section_name,
                duration=n.duration_days,
                employee_id=None,
                employee_name=None,
                earliest_start=0,
                deadline_day=None,
                priority=1,
            ))

    # Индекс для построения ограничений
    section_index = {t.section_id: idx for idx, t in enumerate(tasks)}
    return tasks, section_index


def _collect_dependencies(
    db: Session, section_ids: List[int]
) -> List[Tuple[int, int]]:
    """
    Список (section_id, depends_on_section_id) — для строк календарного плана,
    которые присутствуют в задачах.
    """
    if not section_ids:
        return []
    deps = (
        db.query(SectionDependency)
        .filter(
            SectionDependency.section_id.in_(section_ids),
            SectionDependency.depends_on_section_id.in_(section_ids),
        )
        .all()
    )
    return [(d.section_id, d.depends_on_section_id) for d in deps]


def optimize_schedule(
    db: Session, request: ScheduleOptimizeRequest
) -> ScheduleOptimizeResponse:
    """
    Запустить решатель PuLP по мат. модели 3.2.2.

    Если request.apply=True — сохранить план в БД (создать новые ProjectSchedule
    или обновить даты у существующих).
    """
    project = db.get(Project, request.project_id)
    if project is None:
        return ScheduleOptimizeResponse(
            project_id=request.project_id,
            status="Infeasible",
            objective_value=None,
            total_duration_days=0,
            total_delay_days=0,
            weighted_delay=0.0,
            rows=[],
            message=f"Проект id={request.project_id} не найден",
        )

    tasks, _ = _collect_tasks(db, request.project_id, request.horizon_start)
    if not tasks:
        return ScheduleOptimizeResponse(
            project_id=request.project_id,
            status="Not Solved",
            total_duration_days=0,
            total_delay_days=0,
            weighted_delay=0.0,
            rows=[],
            message=(
                "Нет данных для построения плана. Заполните calendar_schedules "
                "или normative_work_durations для проектных разделов."
            ),
        )

    section_ids = [t.section_id for t in tasks]
    deps = _collect_dependencies(db, section_ids)

    H = max(request.horizon_days, sum(t.duration for t in tasks) + 30)

    # --- Постановка LP-задачи (целочисленная) ---
    prob = pulp.LpProblem("schedule_optimization", pulp.LpMinimize)

    n = len(tasks)
    starts = [
        pulp.LpVariable(f"start_{i}", lowBound=tasks[i].earliest_start, upBound=H, cat="Integer")
        for i in range(n)
    ]
    delays = [
        pulp.LpVariable(f"z_{i}", lowBound=0, upBound=H, cat="Integer")
        for i in range(n)
    ]
    T = pulp.LpVariable("T", lowBound=0, upBound=H, cat="Integer")

    # Ограничения: end_i ≤ T
    for i, t in enumerate(tasks):
        prob += starts[i] + t.duration <= T, f"end_le_T_{i}"

    # Ограничения зависимостей: end_j ≤ start_i
    sec_to_idx = {t.section_id: i for i, t in enumerate(tasks)}
    for sec_id, dep_id in deps:
        i = sec_to_idx.get(sec_id)
        j = sec_to_idx.get(dep_id)
        if i is None or j is None:
            continue
        prob += starts[j] + tasks[j].duration <= starts[i], f"dep_{j}_before_{i}"

    # Ограничения просрочки: z_i ≥ end_i - D_i (если задана D_i)
    for i, t in enumerate(tasks):
        if t.deadline_day is not None:
            prob += delays[i] >= (starts[i] + t.duration) - t.deadline_day, f"delay_{i}"

    # Целевая функция:  α·T + β·Σz_i + γ·Σw_i·z_i + δ·Z_F
    # Z_F (штраф) у нас 0, так как зависимости — жёсткие ограничения.
    obj = (
        request.alpha * T
        + request.beta * pulp.lpSum(delays)
        + request.gamma * pulp.lpSum(tasks[i].priority * delays[i] for i in range(n))
    )
    prob += obj, "Z"

    # --- Решение ---
    solver = pulp.PULP_CBC_CMD(msg=False)
    result = prob.solve(solver)
    status_str = pulp.LpStatus[result]

    if status_str != "Optimal":
        return ScheduleOptimizeResponse(
            project_id=request.project_id,
            status=status_str,
            objective_value=None,
            total_duration_days=0,
            total_delay_days=0,
            weighted_delay=0.0,
            rows=[],
            message=f"Решатель завершился со статусом: {status_str}",
        )

    # --- Извлечение результатов ---
    obj_val = pulp.value(prob.objective)
    total_T = int(pulp.value(T))
    total_delay = int(sum(pulp.value(z) or 0 for z in delays))
    weighted_delay = float(sum(tasks[i].priority * (pulp.value(delays[i]) or 0) for i in range(n)))

    rows: List[OptimizedRow] = []
    for i, t in enumerate(tasks):
        s_day = int(pulp.value(starts[i]))
        e_day = s_day + t.duration
        rows.append(OptimizedRow(
            schedule_id=t.schedule_id,
            section_id=t.section_id,
            section_code=t.section_code,
            section_name=t.section_name,
            employee_id=t.employee_id,
            employee_name=t.employee_name,
            duration_days=t.duration,
            start_date=_day_to_date(s_day, request.horizon_start),
            end_date=_day_to_date(e_day, request.horizon_start),
            control_deadline=_day_to_date(t.deadline_day, request.horizon_start) if t.deadline_day is not None else None,
            delay_days=int(pulp.value(delays[i]) or 0),
            priority=t.priority,
        ))
    # Сортируем по дате старта для удобства
    rows.sort(key=lambda r: (r.start_date, r.section_code))

    # --- Сохранение в БД (если apply=True) ---
    applied = False
    if request.apply:
        # Получаем дефолтный work_status (для новых строк)
        default_status = db.query(WorkStatus).order_by(WorkStatus.sort_order).first()
        if default_status is None:
            default_status = db.query(WorkStatus).first()
        if default_status is None:
            return ScheduleOptimizeResponse(
                project_id=request.project_id,
                status=status_str,
                objective_value=float(obj_val) if obj_val else None,
                total_duration_days=total_T,
                total_delay_days=total_delay,
                weighted_delay=weighted_delay,
                rows=rows,
                applied=False,
                message="Не удалось применить: в справочнике work_statuses нет записей.",
            )

        for row in rows:
            if row.schedule_id is not None:
                existing = db.get(ProjectSchedule, row.schedule_id)
                if existing is not None:
                    existing.start_date = row.start_date
                    existing.end_date = row.end_date
                    existing.duration_days = row.duration_days
                    existing.delay_days = row.delay_days
                    continue
            # Создаём новую строку
            db.add(ProjectSchedule(
                project_id=request.project_id,
                section_id=row.section_id,
                employee_id=row.employee_id,
                status_id=default_status.status_id,
                start_date=row.start_date,
                end_date=row.end_date,
                duration_days=row.duration_days,
                control_deadline=row.control_deadline,
                priority=row.priority,
                delay_days=row.delay_days,
            ))
        db.commit()
        applied = True

    return ScheduleOptimizeResponse(
        project_id=request.project_id,
        status=status_str,
        objective_value=float(obj_val) if obj_val is not None else None,
        total_duration_days=total_T,
        total_delay_days=total_delay,
        weighted_delay=weighted_delay,
        rows=rows,
        applied=applied,
        message="Оптимизация выполнена успешно",
    )
