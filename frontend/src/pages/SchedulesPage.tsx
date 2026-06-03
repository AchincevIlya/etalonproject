/**
 * Страница «Календарные планы».
 *
 * Особенности:
 * - Фильтр обязателен по проекту (план привязан к проекту)
 * - Кнопка «Оптимизировать» запускает решатель оптимального плана
 * - Кнопка «Печать Г.2» открывает выходную форму
 */
import { useEffect, useState } from 'react';
import {
  schedulesApi, projectsApi, projectSectionsApi, employeesApi, workStatusesApi,
  downloadPdf,
} from '../api';
import type {
  ProjectSchedule, Project, ProjectSection, Employee, StatusDict,
  SchedulePrintForm, ScheduleOptimizeResponse,
} from '../types';
import { useAuth } from '../hooks/useAuth';
import {
  PageHeader, Spinner, ErrorBanner, StatusBadge, Pagination, Modal,
} from '../components/UI';
import { Button, Input, Select } from '../components/Form';
import { formatDate, dateForInput } from '../utils/format';
import { extractError } from '../api/client';

interface RowForm {
  section_id: string;
  employee_id: string;
  status_id: string;
  start_date: string;
  end_date: string;
  duration_days: string;
  control_deadline: string;
  priority: string;
}

const EMPTY_ROW: RowForm = {
  section_id: '', employee_id: '', status_id: '',
  start_date: '', end_date: '', duration_days: '',
  control_deadline: '', priority: '1',
};

interface OptForm {
  horizon_start: string;
  alpha: string;
  beta: string;
  gamma: string;
  delta: string;
  apply: boolean;
}

export default function SchedulesPage() {
  const { hasRole } = useAuth();
  const canEdit = hasRole('gip_employee');

  const [projects, setProjects] = useState<Project[]>([]);
  const [sections, setSections] = useState<ProjectSection[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [statuses, setStatuses] = useState<StatusDict[]>([]);

  const [projectId, setProjectId] = useState<number | ''>('');
  const [rows, setRows] = useState<ProjectSchedule[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    projectsApi.list({ page_size: 200 }).then((r) => {
      setProjects(r.items);
      if (r.items.length > 0) setProjectId(r.items[0].project_id);
    });
    projectSectionsApi.list({ page_size: 200 }).then((r) => setSections(r.items));
    employeesApi.list({ page_size: 200 }).then((r) => setEmployees(r.items));
    workStatusesApi.list({ page_size: 50 }).then((r) => setStatuses(r.items));
  }, []);

  const reload = async () => {
    if (!projectId) { setRows([]); setTotal(0); return; }
    setLoading(true);
    setError(null);
    try {
      const r = await schedulesApi.list({ project_id: projectId, page, page_size: 100 });
      setRows(r.items);
      setTotal(r.total);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { reload(); /* eslint-disable-next-line */ }, [projectId, page]);

  // ---- Модал строки ----
  const [rowModalOpen, setRowModalOpen] = useState(false);
  const [editing, setEditing] = useState<ProjectSchedule | null>(null);
  const [rowForm, setRowForm] = useState<RowForm>(EMPTY_ROW);
  const [rowError, setRowError] = useState<string | null>(null);

  const openCreateRow = () => {
    setEditing(null);
    setRowForm({ ...EMPTY_ROW, status_id: statuses[0] ? String(statuses[0].status_id) : '' });
    setRowError(null);
    setRowModalOpen(true);
  };

  const openEditRow = (r: ProjectSchedule) => {
    setEditing(r);
    setRowForm({
      section_id: String(r.section_id),
      employee_id: r.employee_id ? String(r.employee_id) : '',
      status_id: String(r.status_id),
      start_date: dateForInput(r.start_date),
      end_date: dateForInput(r.end_date),
      duration_days: r.duration_days != null ? String(r.duration_days) : '',
      control_deadline: dateForInput(r.control_deadline),
      priority: String(r.priority ?? 1),
    });
    setRowError(null);
    setRowModalOpen(true);
  };

  const saveRow = async () => {
    setRowError(null);
    try {
      const payload: Record<string, unknown> = {
        project_id: projectId,
        section_id: Number(rowForm.section_id),
        employee_id: rowForm.employee_id ? Number(rowForm.employee_id) : null,
        status_id: Number(rowForm.status_id),
        start_date: rowForm.start_date || null,
        end_date: rowForm.end_date || null,
        duration_days: rowForm.duration_days ? Number(rowForm.duration_days) : null,
        control_deadline: rowForm.control_deadline || null,
        priority: Number(rowForm.priority),
      };
      if (editing) {
        await schedulesApi.update(editing.schedule_id, payload);
      } else {
        await schedulesApi.create(payload);
      }
      setRowModalOpen(false);
      reload();
    } catch (err) {
      setRowError(extractError(err));
    }
  };

  const removeRow = async (r: ProjectSchedule) => {
    if (!confirm('Удалить строку календарного плана?')) return;
    try {
      await schedulesApi.remove(r.schedule_id);
      reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  // ---- Печать Г.2 ----
  const [printData, setPrintData] = useState<SchedulePrintForm | null>(null);

  const openPrint = async () => {
    if (!projectId) return;
    try {
      const d = await schedulesApi.printForm(Number(projectId));
      setPrintData(d);
    } catch (err) {
      alert(extractError(err));
    }
  };

  // ---- PuLP-оптимизация ----
  const [optOpen, setOptOpen] = useState(false);
  const [optForm, setOptForm] = useState<OptForm>({
    horizon_start: new Date().toISOString().slice(0, 10),
    alpha: '1', beta: '10', gamma: '5', delta: '100', apply: false,
  });
  const [optResult, setOptResult] = useState<ScheduleOptimizeResponse | null>(null);
  const [optError, setOptError] = useState<string | null>(null);
  const [optLoading, setOptLoading] = useState(false);

  const runOpt = async () => {
    if (!projectId) return;
    setOptLoading(true);
    setOptError(null);
    setOptResult(null);
    try {
      const res = await schedulesApi.optimize({
        project_id: Number(projectId),
        horizon_start: optForm.horizon_start,
        alpha: Number(optForm.alpha),
        beta: Number(optForm.beta),
        gamma: Number(optForm.gamma),
        delta: Number(optForm.delta),
        apply: optForm.apply,
      });
      setOptResult(res);
      if (res.applied) reload();
    } catch (err) {
      setOptError(extractError(err));
    } finally {
      setOptLoading(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Календарные планы"
        subtitle="Календарное планирование проектных работ"
        actions={
          <>
            <Button onClick={openPrint} disabled={!projectId}>Печать</Button>
            {canEdit && (
              <>
                <Button onClick={() => setOptOpen(true)} disabled={!projectId}>
                  Оптимизировать (PuLP)
                </Button>
                <Button variant="primary" onClick={openCreateRow} disabled={!projectId}>
                  + Строка
                </Button>
              </>
            )}
          </>
        }
      />

      <div className="panel mb-4">
        <div className="panel-body">
          <Select
            label="Проект *"
            value={projectId === '' ? '' : String(projectId)}
            onChange={(e) => { setProjectId(e.target.value ? Number(e.target.value) : ''); setPage(1); }}
            placeholder="— выберите проект —"
            options={projects.map((p) => ({ value: p.project_id, label: p.project_name }))}
          />
        </div>
      </div>

      <div className="panel">
        <div className="panel-body p-0">
          <ErrorBanner message={error} />
          {loading ? <Spinner /> : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Раздел</th>
                  <th>Исполнитель</th>
                  <th>Дата начала</th>
                  <th>Дата окончания</th>
                  <th>Длит., дн</th>
                  <th>Контр. срок</th>
                  <th>Просрочка</th>
                  <th>Статус</th>
                  <th className="text-right">Действия</th>
                </tr>
              </thead>
              <tbody>
                {rows.length === 0 ? (
                  <tr><td colSpan={9} className="text-center text-slate-400 py-8">Нет данных</td></tr>
                ) : rows.map((r) => (
                  <tr key={r.schedule_id}>
                    <td>
                      <div className="font-medium">{r.section?.section_code}</div>
                      <div className="text-xs text-slate-500">{r.section?.section_name}</div>
                    </td>
                    <td>{r.employee?.full_name ?? '—'}</td>
                    <td className="whitespace-nowrap">{formatDate(r.start_date)}</td>
                    <td className="whitespace-nowrap">{formatDate(r.end_date)}</td>
                    <td>{r.duration_days ?? '—'}</td>
                    <td className="whitespace-nowrap">{formatDate(r.control_deadline)}</td>
                    <td className={(r.delay_days ?? 0) > 0 ? 'text-statusErr font-semibold' : ''}>
                      {r.delay_days ?? 0}
                    </td>
                    <td><StatusBadge status={r.status?.status_name} /></td>
                    <td className="text-right whitespace-nowrap">
                      {canEdit && (
                        <>
                          <button className="text-xs text-accent hover:underline mr-2"
                                  onClick={() => openEditRow(r)}>Изменить</button>
                          <button className="text-xs text-statusErr hover:underline"
                                  onClick={() => removeRow(r)}>Удалить</button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div className="px-4 pb-3">
            <Pagination page={page} pageSize={100} total={total} onChange={setPage} />
          </div>
        </div>
      </div>

      {/* --- Модал строки --- */}
      <Modal
        open={rowModalOpen}
        title={editing ? 'Редактирование строки' : 'Новая строка календарного плана'}
        onClose={() => setRowModalOpen(false)}
        width="max-w-2xl"
        footer={
          <>
            <Button onClick={() => setRowModalOpen(false)}>Отмена</Button>
            <Button variant="primary" onClick={saveRow}>Сохранить</Button>
          </>
        }
      >
        <ErrorBanner message={rowError} />
        <div className="grid grid-cols-2 gap-3">
          <Select
            label="Проектный раздел *"
            value={rowForm.section_id}
            onChange={(e) => setRowForm({ ...rowForm, section_id: e.target.value })}
            placeholder="— выберите —"
            options={sections.map((s) => ({ value: s.section_id, label: `${s.section_code} — ${s.section_name}` }))}
          />
          <Select
            label="Ответственный исполнитель"
            value={rowForm.employee_id}
            onChange={(e) => setRowForm({ ...rowForm, employee_id: e.target.value })}
            placeholder="— не назначен —"
            options={employees.map((e) => ({ value: e.employee_id, label: e.full_name }))}
          />
        </div>
        <div className="grid grid-cols-3 gap-3">
          <Input
            label="Дата начала работ"
            type="date"
            value={rowForm.start_date}
            onChange={(e) => setRowForm({ ...rowForm, start_date: e.target.value })}
          />
          <Input
            label="Дата окончания работ"
            type="date"
            value={rowForm.end_date}
            onChange={(e) => setRowForm({ ...rowForm, end_date: e.target.value })}
          />
          <Input
            label="Длительность, дн"
            type="number"
            min={0}
            value={rowForm.duration_days}
            onChange={(e) => setRowForm({ ...rowForm, duration_days: e.target.value })}
          />
        </div>
        <div className="grid grid-cols-3 gap-3">
          <Input
            label="Контрольный срок"
            type="date"
            value={rowForm.control_deadline}
            onChange={(e) => setRowForm({ ...rowForm, control_deadline: e.target.value })}
          />
          <Input
            label="Приоритет"
            type="number"
            min={0}
            value={rowForm.priority}
            onChange={(e) => setRowForm({ ...rowForm, priority: e.target.value })}
          />
          <Select
            label="Статус выполнения *"
            value={rowForm.status_id}
            onChange={(e) => setRowForm({ ...rowForm, status_id: e.target.value })}
            options={statuses.map((s) => ({ value: s.status_id, label: s.status_name }))}
          />
        </div>
      </Modal>

      {/* --- Модал оптимизации PuLP --- */}
      <Modal
        open={optOpen}
        title="Оптимизация календарного плана (PuLP)"
        onClose={() => { setOptOpen(false); setOptResult(null); setOptError(null); }}
        width="max-w-3xl"
        footer={
          <>
            <Button onClick={() => { setOptOpen(false); setOptResult(null); }}>Закрыть</Button>
            <Button variant="primary" onClick={runOpt} disabled={optLoading}>
              {optLoading ? 'Расчёт...' : 'Запустить'}
            </Button>
          </>
        }
      >
        <div className="text-xs text-slate-500 mb-3">
          Параметры оптимизации:
          <code className="ml-1 text-slate-700">Z = α·T + β·Σz_i + γ·Σw_i·z_i + δ·Z_F → min</code>
        </div>
        <ErrorBanner message={optError} />
        <div className="grid grid-cols-3 gap-3">
          <Input
            label="Дата старта горизонта"
            type="date"
            value={optForm.horizon_start}
            onChange={(e) => setOptForm({ ...optForm, horizon_start: e.target.value })}
          />
          <Input label="α (длительность)" type="number" step="0.1"
                 value={optForm.alpha}
                 onChange={(e) => setOptForm({ ...optForm, alpha: e.target.value })} />
          <Input label="β (суммар. просрочка)" type="number" step="0.1"
                 value={optForm.beta}
                 onChange={(e) => setOptForm({ ...optForm, beta: e.target.value })} />
          <Input label="γ (взвешенная просрочка)" type="number" step="0.1"
                 value={optForm.gamma}
                 onChange={(e) => setOptForm({ ...optForm, gamma: e.target.value })} />
          <Input label="δ (штраф нарушений)" type="number" step="0.1"
                 value={optForm.delta}
                 onChange={(e) => setOptForm({ ...optForm, delta: e.target.value })} />
          <div className="form-group flex items-end">
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={optForm.apply}
                onChange={(e) => setOptForm({ ...optForm, apply: e.target.checked })}
              />
              Применить (сохранить в БД)
            </label>
          </div>
        </div>

        {optResult && (
          <div className="mt-4">
            <div className={`badge ${optResult.status === 'Optimal' ? 'bg-green-100 text-statusOk' : 'bg-red-100 text-statusErr'} mb-3`}>
              Статус решателя: {optResult.status}
            </div>
            {optResult.message && <div className="text-xs text-slate-500 mb-2">{optResult.message}</div>}
            <div className="grid grid-cols-3 gap-3 text-sm mb-3">
              <Metric label="Z (целевая функция)" value={optResult.objective_value?.toFixed(2) ?? '—'} />
              <Metric label="T (общая длит., дн)" value={String(optResult.total_duration_days)} />
              <Metric label="Σ z_i (просрочка, дн)" value={String(optResult.total_delay_days)} />
            </div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Раздел</th>
                  <th>Исполнитель</th>
                  <th>Старт</th>
                  <th>Окончание</th>
                  <th>Длит.</th>
                  <th>Просрочка z_i</th>
                </tr>
              </thead>
              <tbody>
                {optResult.rows.map((r, i) => (
                  <tr key={i}>
                    <td>{r.section_code} — {r.section_name}</td>
                    <td>{r.employee_name ?? '—'}</td>
                    <td className="whitespace-nowrap">{formatDate(r.start_date)}</td>
                    <td className="whitespace-nowrap">{formatDate(r.end_date)}</td>
                    <td>{r.duration_days}</td>
                    <td className={r.delay_days > 0 ? 'text-statusErr font-semibold' : ''}>{r.delay_days}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {optResult.applied && (
              <div className="text-xs text-statusOk mt-2">✓ План сохранён в базе данных</div>
            )}
          </div>
        )}
      </Modal>

      {/* --- Модал печати Г.2 --- */}
      <Modal
        open={printData !== null}
        title={`Календарный план — ${printData?.project_name ?? ''}`}
        onClose={() => setPrintData(null)}
        width="max-w-5xl"
        footer={
          <>
            <Button onClick={() => setPrintData(null)}>Закрыть</Button>
            <Button onClick={() => {
              if (printData) downloadPdf(`/schedules/project/${printData.project_id}/print-pdf`, `Schedule_project_${printData.project_id}.pdf`);
            }}>Скачать PDF</Button>
            <Button variant="primary" onClick={() => window.print()}>Печать</Button>
          </>
        }
      >
        {printData && <PrintFormG2 data={printData} />}
      </Modal>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="border border-slate-200 rounded p-2">
      <div className="text-xs text-slate-500">{label}</div>
      <div className="text-lg font-semibold">{value}</div>
    </div>
  );
}

function PrintFormG2({ data }: { data: SchedulePrintForm }) {
  return (
    <div className="print-area text-sm">
      <div className="text-center mb-4">
        <div className="text-xs uppercase tracking-wider">ООО «ЭталонПроект»</div>
        <h2 className="text-lg font-semibold mt-2">Календарный план проектных работ</h2>
        <div className="text-xs mt-1">
          {data.project_name} · Заказчик: {data.customer_name}
        </div>
        <div className="text-xs mt-1">
          Срок: {formatDate(data.design_start_date)} — {formatDate(data.design_end_date)}
        </div>
      </div>
      <table className="data-table">
        <thead>
          <tr>
            <th>Проектный раздел</th>
            <th>Ответственный исполнитель</th>
            <th>Дата начала</th>
            <th>Дата окончания</th>
            <th>Длительность, дн</th>
            <th>Статус выполнения</th>
          </tr>
        </thead>
        <tbody>
          {data.rows.map((r) => (
            <tr key={r.schedule_id}>
              <td>{r.section_name}</td>
              <td>{r.full_name ?? '—'}</td>
              <td className="whitespace-nowrap">{formatDate(r.start_date)}</td>
              <td className="whitespace-nowrap">{formatDate(r.end_date)}</td>
              <td>{r.duration_days ?? '—'}</td>
              <td>{r.status_name}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="grid grid-cols-2 gap-8 mt-10">
        <SignBlock title="Главный инженер проекта" name={data.chief_engineer_name} />
        <SignBlock title="Руководитель проекта" name={data.project_manager_name} />
      </div>
    </div>
  );
}

function SignBlock({ title, name }: { title: string; name?: string | null }) {
  return (
    <div>
      <div className="text-xs text-slate-500">{title}</div>
      <div className="border-b border-slate-400 h-8 mt-3" />
      <div className="text-sm mt-1">{name || '—'}</div>
    </div>
  );
}
