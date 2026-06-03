/**
 * Страница «Проектные решения».
 *
 * - ГИП/админ: CRUD решений
 * - Руководитель проекта/админ: согласование (PATCH /decisions/{id}/approve)
 * - Печать Г.3 для всех
 */
import { useEffect, useState } from 'react';
import {
  decisionsApi, projectsApi, projectSectionsApi, employeesApi, documentStatusesApi,
  downloadPdf,
} from '../api';
import type {
  ProjectDecision, Project, ProjectSection, Employee, StatusDict,
  DecisionPrintForm,
} from '../types';
import { useAuth } from '../hooks/useAuth';
import {
  PageHeader, Spinner, ErrorBanner, StatusBadge, Pagination, Modal,
} from '../components/UI';
import { Button, Input, Select, Textarea } from '../components/Form';
import { formatDate, dateForInput } from '../utils/format';
import { extractError } from '../api/client';

interface DecForm {
  section_id: string;
  employee_id: string;
  decision_text: string;
  notes: string;
  approval_status: string;
}

const EMPTY_FORM: DecForm = {
  section_id: '', employee_id: '', decision_text: '', notes: '', approval_status: '',
};

export default function DecisionsPage() {
  const { hasRole } = useAuth();
  const canEdit = hasRole('gip_employee');
  const canApprove = hasRole('project_lead');

  const [projects, setProjects] = useState<Project[]>([]);
  const [sections, setSections] = useState<ProjectSection[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [statuses, setStatuses] = useState<StatusDict[]>([]);

  const [projectId, setProjectId] = useState<number | ''>('');
  const [rows, setRows] = useState<ProjectDecision[]>([]);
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
    documentStatusesApi.list({ page_size: 50 }).then((r) => setStatuses(r.items));
  }, []);

  const reload = async () => {
    if (!projectId) { setRows([]); setTotal(0); return; }
    setLoading(true);
    setError(null);
    try {
      const r = await decisionsApi.list({ project_id: projectId, page, page_size: 100 });
      setRows(r.items);
      setTotal(r.total);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { reload(); /* eslint-disable-next-line */ }, [projectId, page]);

  // ---- Модал создания/редактирования ----
  const [editOpen, setEditOpen] = useState(false);
  const [editing, setEditing] = useState<ProjectDecision | null>(null);
  const [form, setForm] = useState<DecForm>(EMPTY_FORM);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const openCreate = () => {
    setEditing(null);
    setForm(EMPTY_FORM);
    setSubmitError(null);
    setEditOpen(true);
  };

  const openEdit = (d: ProjectDecision) => {
    setEditing(d);
    setForm({
      section_id: String(d.section_id),
      employee_id: d.employee_id ? String(d.employee_id) : '',
      decision_text: d.decision_text,
      notes: d.notes ?? '',
      approval_status: d.approval_status ? String(d.approval_status) : '',
    });
    setSubmitError(null);
    setEditOpen(true);
  };

  const save = async () => {
    setSubmitError(null);
    try {
      const payload: Record<string, unknown> = {
        project_id: projectId,
        section_id: Number(form.section_id),
        employee_id: form.employee_id ? Number(form.employee_id) : null,
        decision_text: form.decision_text,
        notes: form.notes || null,
        approval_status: form.approval_status ? Number(form.approval_status) : null,
      };
      if (editing) await decisionsApi.update(editing.decision_id, payload);
      else await decisionsApi.create(payload);
      setEditOpen(false);
      reload();
    } catch (err) {
      setSubmitError(extractError(err));
    }
  };

  const remove = async (d: ProjectDecision) => {
    if (!confirm('Удалить проектное решение?')) return;
    try {
      await decisionsApi.remove(d.decision_id);
      reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  // ---- Модал согласования ----
  const [apprOpen, setApprOpen] = useState(false);
  const [apprTarget, setApprTarget] = useState<ProjectDecision | null>(null);
  const [apprStatus, setApprStatus] = useState('');
  const [apprDate, setApprDate] = useState('');
  const [apprNotes, setApprNotes] = useState('');

  const openApprove = (d: ProjectDecision) => {
    setApprTarget(d);
    setApprStatus(d.approval_status ? String(d.approval_status) : '');
    setApprDate(new Date().toISOString().slice(0, 10));
    setApprNotes(d.notes ?? '');
    setApprOpen(true);
  };

  const submitApprove = async () => {
    if (!apprTarget) return;
    try {
      await decisionsApi.approve(apprTarget.decision_id, {
        approval_status: Number(apprStatus),
        approval_date: apprDate || undefined,
        notes: apprNotes || undefined,
      });
      setApprOpen(false);
      reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  // ---- Печать Г.3 ----
  const [printData, setPrintData] = useState<DecisionPrintForm | null>(null);
  const openPrint = async () => {
    if (!projectId) return;
    try {
      const d = await decisionsApi.printForm(Number(projectId));
      setPrintData(d);
    } catch (err) {
      alert(extractError(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Ведомость проектных решений"
        subtitle="Ведение перечня проектных решений"
        actions={
          <>
            <Button onClick={openPrint} disabled={!projectId}>Печать</Button>
            {canEdit && (
              <Button variant="primary" onClick={openCreate} disabled={!projectId}>
                + Решение
              </Button>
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
                  <th>Проектное решение</th>
                  <th>Исполнитель</th>
                  <th>Статус согласования</th>
                  <th>Дата согласования</th>
                  <th>Примечание</th>
                  <th className="text-right">Действия</th>
                </tr>
              </thead>
              <tbody>
                {rows.length === 0 ? (
                  <tr><td colSpan={7} className="text-center text-slate-400 py-8">Нет данных</td></tr>
                ) : rows.map((d) => (
                  <tr key={d.decision_id}>
                    <td>
                      <div className="font-medium">{d.section?.section_code}</div>
                      <div className="text-xs text-slate-500">{d.section?.section_name}</div>
                    </td>
                    <td className="max-w-md whitespace-pre-line">{d.decision_text}</td>
                    <td>{d.employee?.full_name ?? '—'}</td>
                    <td><StatusBadge status={d.status?.status_name} /></td>
                    <td className="whitespace-nowrap">{formatDate(d.approval_date)}</td>
                    <td className="text-slate-600 text-xs max-w-xs">{d.notes ?? '—'}</td>
                    <td className="text-right whitespace-nowrap">
                      {canApprove && (
                        <button className="text-xs text-accent hover:underline mr-2"
                                onClick={() => openApprove(d)}>Согласовать</button>
                      )}
                      {canEdit && (
                        <>
                          <button className="text-xs text-accent hover:underline mr-2"
                                  onClick={() => openEdit(d)}>Изменить</button>
                          <button className="text-xs text-statusErr hover:underline"
                                  onClick={() => remove(d)}>Удалить</button>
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

      {/* --- Модал создания/редактирования --- */}
      <Modal
        open={editOpen}
        title={editing ? 'Редактирование проектного решения' : 'Новое проектное решение'}
        onClose={() => setEditOpen(false)}
        width="max-w-3xl"
        footer={
          <>
            <Button onClick={() => setEditOpen(false)}>Отмена</Button>
            <Button variant="primary" onClick={save}>Сохранить</Button>
          </>
        }
      >
        <ErrorBanner message={submitError} />
        <div className="grid grid-cols-2 gap-3">
          <Select
            label="Проектный раздел *"
            value={form.section_id}
            onChange={(e) => setForm({ ...form, section_id: e.target.value })}
            placeholder="— выберите —"
            options={sections.map((s) => ({ value: s.section_id, label: `${s.section_code} — ${s.section_name}` }))}
          />
          <Select
            label="Ответственный исполнитель"
            value={form.employee_id}
            onChange={(e) => setForm({ ...form, employee_id: e.target.value })}
            placeholder="— не назначен —"
            options={employees.map((e) => ({ value: e.employee_id, label: e.full_name }))}
          />
        </div>
        <Textarea
          label="Проектное решение *"
          rows={4}
          value={form.decision_text}
          onChange={(e) => setForm({ ...form, decision_text: e.target.value })}
        />
        <Select
          label="Статус согласования"
          value={form.approval_status}
          onChange={(e) => setForm({ ...form, approval_status: e.target.value })}
          placeholder="— не задан —"
          options={statuses.map((s) => ({ value: s.status_id, label: s.status_name }))}
        />
        <Textarea
          label="Примечание"
          rows={2}
          value={form.notes}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
        />
      </Modal>

      {/* --- Модал согласования --- */}
      <Modal
        open={apprOpen}
        title="Согласование проектного решения"
        onClose={() => setApprOpen(false)}
        width="max-w-lg"
        footer={
          <>
            <Button onClick={() => setApprOpen(false)}>Отмена</Button>
            <Button variant="primary" onClick={submitApprove}>Применить</Button>
          </>
        }
      >
        {apprTarget && (
          <>
            <div className="text-sm text-slate-600 mb-3">
              <div className="text-xs text-slate-500">Раздел: {apprTarget.section?.section_code}</div>
              <div className="mt-1 italic">«{apprTarget.decision_text.slice(0, 200)}…»</div>
            </div>
            <Select
              label="Новый статус *"
              value={apprStatus}
              onChange={(e) => setApprStatus(e.target.value)}
              placeholder="— выберите —"
              options={statuses.map((s) => ({ value: s.status_id, label: s.status_name }))}
            />
            <Input
              label="Дата согласования"
              type="date"
              value={apprDate}
              onChange={(e) => setApprDate(e.target.value)}
            />
            <Textarea
              label="Примечание (опционально)"
              rows={2}
              value={apprNotes}
              onChange={(e) => setApprNotes(e.target.value)}
            />
          </>
        )}
      </Modal>

      {/* --- Модал печати Г.3 --- */}
      <Modal
        open={printData !== null}
        title={`Ведомость проектных решений — ${printData?.project_name ?? ''}`}
        onClose={() => setPrintData(null)}
        width="max-w-5xl"
        footer={
          <>
            <Button onClick={() => setPrintData(null)}>Закрыть</Button>
            <Button onClick={() => {
              if (printData) downloadPdf(`/decisions/project/${printData.project_id}/print-pdf`, `Decisions_project_${printData.project_id}.pdf`);
            }}>Скачать PDF</Button>
            <Button variant="primary" onClick={() => window.print()}>Печать</Button>
          </>
        }
      >
        {printData && <PrintFormG3 data={printData} />}
      </Modal>
    </div>
  );
}

function PrintFormG3({ data }: { data: DecisionPrintForm }) {
  return (
    <div className="print-area text-sm">
      <div className="text-center mb-4">
        <div className="text-xs uppercase tracking-wider">ООО «ЭталонПроект»</div>
        <h2 className="text-lg font-semibold mt-2">Ведомость проектных решений</h2>
        <div className="text-xs mt-1">
          {data.project_name} · Заказчик: {data.customer_name}
        </div>
      </div>
      <table className="data-table">
        <thead>
          <tr>
            <th>Проектный раздел</th>
            <th>Проектное решение</th>
            <th>Ответственный исполнитель</th>
            <th>Статус согласования</th>
            <th>Примечание</th>
          </tr>
        </thead>
        <tbody>
          {data.rows.map((r) => (
            <tr key={r.decision_id}>
              <td>{r.section_name}</td>
              <td className="whitespace-pre-line">{r.decision_text}</td>
              <td>{r.full_name ?? '—'}</td>
              <td>{r.status_name ?? '—'}</td>
              <td className="text-xs">{r.notes ?? '—'}</td>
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
