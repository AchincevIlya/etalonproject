/**
 * Главная панель. Показывает счётчики по основным сущностям
 * и список последних проектов. Состав показателей зависит от роли:
 * - admin: только сотрудники (документы проекта ему недоступны);
 * - gip_employee / project_lead: все шесть показателей по проектной работе.
 */
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  projectsApi, technicalTasksApi, schedulesApi,
  decisionsApi, commentsApi, employeesApi,
} from '../api';
import type { Project } from '../types';
import { PageHeader, Spinner, ErrorBanner, StatusBadge } from '../components/UI';
import { formatDate, projectStatusLabel } from '../utils/format';
import { extractError } from '../api/client';
import { useAuth } from '../hooks/useAuth';

interface Stats {
  projects?: number;
  technicalTasks?: number;
  schedules?: number;
  decisions?: number;
  comments?: number;
  employees?: number;
}

export default function DashboardPage() {
  const { user, hasRole } = useAuth();
  const isAdmin = hasRole('admin');

  const [stats, setStats] = useState<Stats | null>(null);
  const [latest, setLatest] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        if (isAdmin) {
          // Админу доступны только сотрудники
          const e = await employeesApi.list({ page: 1, page_size: 1 });
          if (cancelled) return;
          setStats({ employees: e.total });
        } else {
          // ГИП и руководитель видят все показатели по документам
          const [p, tt, s, d, c, e] = await Promise.all([
            projectsApi.list({ page: 1, page_size: 5 }),
            technicalTasksApi.list({ page: 1, page_size: 1 }),
            schedulesApi.list({ page: 1, page_size: 1 }),
            decisionsApi.list({ page: 1, page_size: 1 }),
            commentsApi.list({ page: 1, page_size: 1 }),
            employeesApi.list({ page: 1, page_size: 1 }),
          ]);
          if (cancelled) return;
          setStats({
            projects: p.total,
            technicalTasks: tt.total,
            schedules: s.total,
            decisions: d.total,
            comments: c.total,
            employees: e.total,
          });
          setLatest(p.items);
        }
      } catch (err) {
        if (!cancelled) setError(extractError(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [isAdmin]);

  if (loading) return <Spinner label="Загрузка показателей..." />;

  return (
    <div>
      <PageHeader
        title={`Добро пожаловать, ${user?.full_name ?? ''}`}
        subtitle={isAdmin
          ? 'Администрирование системы: пользователи, справочники, сотрудники'
          : 'Главная панель системы управления проектированием'}
      />
      <ErrorBanner message={error} />

      {stats && !isAdmin && (
        <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-3 mb-6">
          <StatCard label="Проекты" value={stats.projects ?? 0} to="/projects" />
          <StatCard label="Технические задания" value={stats.technicalTasks ?? 0} to="/technical-tasks" />
          <StatCard label="Строки календ. планов" value={stats.schedules ?? 0} to="/schedules" />
          <StatCard label="Проектные решения" value={stats.decisions ?? 0} to="/decisions" />
          <StatCard label="Замечания" value={stats.comments ?? 0} to="/comments" />
          <StatCard label="Сотрудники" value={stats.employees ?? 0} to="/employees" />
        </div>
      )}

      {/* Для админа — короткие карточки, ведущие в доступные разделы */}
      {stats && isAdmin && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-6">
          <StatCard label="Сотрудники" value={stats.employees ?? 0} to="/employees" />
          <StatCard label="Справочники" value={9} to="/dictionaries" />
          <StatCard label="Администрирование" value={3} to="/administration" />
        </div>
      )}

      {/* Список последних проектов — только для ГИП и руководителя */}
      {!isAdmin && (
        <div className="panel">
          <div className="panel-header">
            <h3 className="font-semibold text-slate-800">Последние проекты</h3>
            <Link to="/projects" className="text-sm text-accent hover:underline">
              Все проекты →
            </Link>
          </div>
          <div className="panel-body p-0">
            {latest.length === 0 ? (
              <div className="text-center py-8 text-slate-400 text-sm">Нет проектов</div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>№</th>
                    <th>Наименование проекта</th>
                    <th>Срок проектирования</th>
                    <th>Статус</th>
                  </tr>
                </thead>
                <tbody>
                  {latest.map((p) => (
                    <tr key={p.project_id}>
                      <td className="text-slate-500">{p.project_id}</td>
                      <td>
                        <Link to="/projects" className="text-accent hover:underline">
                          {p.project_name}
                        </Link>
                        {p.object_name && (
                          <div className="text-xs text-slate-500 mt-0.5">{p.object_name}</div>
                        )}
                      </td>
                      <td className="text-slate-600">
                        {formatDate(p.design_start_date)} — {formatDate(p.design_end_date)}
                      </td>
                      <td>
                        <StatusBadge status={projectStatusLabel(p.project_status)} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value, to }: { label: string; value: number; to: string }) {
  return (
    <Link to={to} className="panel hover:shadow-md transition-shadow">
      <div className="panel-body">
        <div className="text-xs text-slate-500 uppercase tracking-wide">{label}</div>
        <div className="text-2xl font-semibold text-slate-800 mt-1">{value}</div>
      </div>
    </Link>
  );
}
