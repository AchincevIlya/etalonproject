/**
 * Страница «Сводная ведомость устранения замечаний».
 *
 * - Перенос замечаний из 3 таблиц-источников (POST /comments/transfer)
 * - Закрытие замечания (PATCH /comments/{id}/close)
 * - Печать Г.4
 */
import { useEffect, useState } from 'react';
import {
  commentsApi, projectsApi, projectSectionsApi, employeesApi, commentStatusesApi,
  downloadPdf,
} from '../api';
import type {
  ProjectComment, Project, ProjectSection, Employee, StatusDict,
  CommentPrintForm,
} from '../types';
import { useAuth } from '../hooks/useAuth';
import {
  PageHeader, Spinner, ErrorBanner, StatusBadge, Pagination, Modal,
} from '../components/UI';
import { Button, Input, Select, Textarea } from '../components/Form';
import { formatDate, dateForInput, commentSourceLabel, COMMENT_SOURCE_OPTIONS } from '../utils/format';
import { extractError } from '../api/client';

interface CmtForm {
  section_id: string;
  employee_id: string;
  status_id: string;
  comment_source: string;
  comment_text: string;
  deadline_date: string;
}

const EMPTY_FORM: CmtForm = {
  section_id: '', employee_id: '', status_id: '',
  comment_source: 'internal_check', comment_text: '', deadline_date: '',
};

export default function CommentsPage() {
  const { hasRole } = useAuth();
  const canEdit = hasRole('gip_employee');

  const [projects, setProjects] = useState<Project[]>([]);
  const [sections, setSections] = useState<ProjectSection[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [statuses, setStatuses] = useState<StatusDict[]>([]);

  const [projectId, setProjectId] = useState<number | ''>('');
  const [sourceFilter, setSourceFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [rows, setRows] = useState<ProjectComment[]>([]);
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
    commentStatusesApi.list({ page_size: 50 }).then((r) => setStatuses(r.items));
  }, []);

  const reload = async () => {
    if (!projectId) { setRows([]); setTotal(0); return; }
    setLoading(true);
    setError(null);
    try {
      const r = await commentsApi.list({
        project_id: projectId,
        comment_source: sourceFilter || undefined,
        status_id: statusFilter ? Number(statusFilter) : undefined,
        page, page_size: 100,
      });
      setRows(r.items);
      setTotal(r.total);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { reload(); /* eslint-disable-next-line */ },
    [projectId, page, sourceFilter, statusFilter]);

  // ---- Перенос из источников ----
  const transfer = async () => {
    if (!projectId) return;
    if (!confirm('Перенести все непереанесённые замечания из таблиц-источников?')) return;
    try {
      const res = await commentsApi.transfer(Number(projectId));
      alert(`Перенос завершён.
  Внутренняя проверка: ${res.transferred_internal}
  Заказчик: ${res.transferred_customer}
  Экспертиза: ${res.transferred_expert}
  Всего: ${res.total}`);
      reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  // ---- Модал создания/редактирования вручную ----
  const [editOpen, setEditOpen] = useState(false);
  const [editing, setEditing] = useState<ProjectComment | null>(null);
  const [form, setForm] = useState<CmtForm>(EMPTY_FORM);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const openCreate = () => {
    setEditing(null);
    setForm({ ...EMPTY_FORM, status_id: statuses[0] ? String(statuses[0].status_id) : '' });
    setSubmitError(null);
    setEditOpen(true);
  };

  const openEdit = (c: ProjectComment) => {
    setEditing(c);
    setForm({
      section_id: c.section_id ? String(c.section_id) : '',
      employee_id: c.employee_id ? String(c.employee_id) : '',
      status_id: String(c.status_id),
      comment_source: c.comment_source,
      comment_text: c.comment_text,
      deadline_date: dateForInput(c.deadline_date),
    });
    setSubmitError(null);
    setEditOpen(true);
  };

  const save = async () => {
    setSubmitError(null);
    try {
      const payload: Record<string, unknown> = {
        project_id: projectId,
        section_id: form.section_id ? Number(form.section_id) : null,
        employee_id: form.employee_id ? Number(form.employee_id) : null,
        status_id: Number(form.status_id),
        comment_source: form.comment_source,
        comment_text: form.comment_text,
        deadline_date: form.deadline_date || null,
      };
      if (editing) await commentsApi.update(editing.comment_id, payload);
      else await commentsApi.create(payload);
      setEditOpen(false);
      reload();
    } catch (err) {
      setSubmitError(extractError(err));
    }
  };

  const remove = async (c: ProjectComment) => {
    if (!confirm('Удалить замечание?')) return;
    try {
      await commentsApi.remove(c.comment_id);
      reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  // ---- Модал закрытия ----
  // Закрытие замечания — необратимая операция: проставляется дата закрытия,
  // статус автоматически становится «Устранено». Никаких других опций нет.
  const [closeOpen, setCloseOpen] = useState(false);
  const [closeTarget, setCloseTarget] = useState<ProjectComment | null>(null);
  const [closeDate, setCloseDate] = useState('');

  const openClose = (c: ProjectComment) => {
    setCloseTarget(c);
    setCloseDate(new Date().toISOString().slice(0, 10));
    setCloseOpen(true);
  };

  const submitClose = async () => {
    if (!closeTarget) return;
    if (!closeDate) {
      alert('Укажите дату закрытия замечания.');
      return;
    }
    try {
      // Статус «Устранено» проставляется автоматически на сервере.
      await commentsApi.close(closeTarget.comment_id, {
        close_date: closeDate,
      });
      setCloseOpen(false);
      reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  // ---- Печать Г.4 ----
  const [printData, setPrintData] = useState<CommentPrintForm | null>(null);
  const openPrint = async () => {
    if (!projectId) return;
    try {
      const d = await commentsApi.printForm(Number(projectId));
      setPrintData(d);
    } catch (err) {
      alert(extractError(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Сводная ведомость замечаний"
        subtitle="Учёт замечаний к проектной документации"
        actions={
          <>
            <Button onClick={openPrint} disabled={!projectId}>Печать</Button>
            {canEdit && (
              <>
                <Button onClick={transfer} disabled={!projectId}>
                  Перенести из источников
                </Button>
                <Button variant="primary" onClick={openCreate} disabled={!projectId}>
                  + Замечание
                </Button>
              </>
            )}
          </>
        }
      />

      <div className="panel mb-4">
        <div className="panel-body grid grid-cols-3 gap-3">
          <Select
            label="Проект *"
            value={projectId === '' ? '' : String(projectId)}
            onChange={(e) => { setProjectId(e.target.value ? Number(e.target.value) : ''); setPage(1); }}
            placeholder="— выберите —"
            options={projects.map((p) => ({ value: p.project_id, label: p.project_name }))}
          />
          <Select
            label="Источник"
            value={sourceFilter}
            onChange={(e) => { setSourceFilter(e.target.value); setPage(1); }}
            placeholder="Все"
            options={COMMENT_SOURCE_OPTIONS}
          />
          <Select
            label="Статус"
            value={statusFilter}
            onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
            placeholder="Все"
            options={statuses.map((s) => ({ value: s.status_id, label: s.status_name }))}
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
                  <th>Источник</th>
                  <th>Текст замечания</th>
                  <th>Исполнитель</th>
                  <th>Срок устранения</th>
                  <th>Статус</th>
                  <th>Дата закрытия</th>
                  <th className="text-right">Действия</th>
                </tr>
              </thead>
              <tbody>
                {rows.length === 0 ? (
                  <tr><td colSpan={7} className="text-center text-slate-400 py-8">Нет данных</td></tr>
                ) : rows.map((c) => (
                  <tr key={c.comment_id}>
                    <td className="whitespace-nowrap">{commentSourceLabel(c.comment_source)}</td>
                    <td className="max-w-md">
                      {c.section?.section_code && (
                        <span className="text-xs text-slate-500 mr-2">[{c.section.section_code}]</span>
                      )}
                      <span className="whitespace-pre-line">{c.comment_text}</span>
                    </td>
                    <td>{c.employee?.full_name ?? '—'}</td>
                    <td className="whitespace-nowrap">{formatDate(c.deadline_date)}</td>
                    <td><StatusBadge status={c.status?.status_name} /></td>
                    <td className="whitespace-nowrap">{formatDate(c.close_date)}</td>
                    <td className="text-right whitespace-nowrap">
                      {canEdit && !c.close_date && (
                        <button className="text-xs text-statusOk hover:underline mr-2"
                                onClick={() => openClose(c)}>Закрыть</button>
                      )}
                      {canEdit && (
                        <>
                          <button className="text-xs text-accent hover:underline mr-2"
                                  onClick={() => openEdit(c)}>Изменить</button>
                          <button className="text-xs text-statusErr hover:underline"
                                  onClick={() => remove(c)}>Удалить</button>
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
        title={editing ? 'Редактирование замечания' : 'Новое замечание'}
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
            label="Источник *"
            value={form.comment_source}
            onChange={(e) => setForm({ ...form, comment_source: e.target.value })}
            options={COMMENT_SOURCE_OPTIONS}
          />
          <Select
            label="Статус *"
            value={form.status_id}
            onChange={(e) => setForm({ ...form, status_id: e.target.value })}
            options={statuses.map((s) => ({ value: s.status_id, label: s.status_name }))}
          />
          <Select
            label="Проектный раздел"
            value={form.section_id}
            onChange={(e) => setForm({ ...form, section_id: e.target.value })}
            placeholder="— не задан —"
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
        <Input
          label="Срок устранения"
          type="date"
          value={form.deadline_date}
          onChange={(e) => setForm({ ...form, deadline_date: e.target.value })}
        />
        <Textarea
          label="Описание замечания *"
          rows={4}
          value={form.comment_text}
          onChange={(e) => setForm({ ...form, comment_text: e.target.value })}
        />
      </Modal>

      {/* --- Модал закрытия --- */}
      <Modal
        open={closeOpen}
        title="Закрытие замечания"
        onClose={() => setCloseOpen(false)}
        width="max-w-md"
        footer={
          <>
            <Button onClick={() => setCloseOpen(false)}>Отмена</Button>
            <Button variant="primary" onClick={submitClose}>Закрыть замечание</Button>
          </>
        }
      >
        {closeTarget && (
          <div className="text-sm text-slate-600 italic mb-3">
            «{closeTarget.comment_text.slice(0, 200)}…»
          </div>
        )}
        <Input
          label="Дата закрытия *"
          type="date"
          value={closeDate}
          onChange={(e) => setCloseDate(e.target.value)}
        />
        <div className="text-xs text-slate-500 mt-2">
          После подтверждения статус замечания автоматически изменится на «Устранено».
          Это действие необратимо: статус нельзя будет изменить иначе как через редактирование записи.
        </div>
      </Modal>

      {/* --- Модал печати Г.4 --- */}
      <Modal
        open={printData !== null}
        title={`Сводная ведомость замечаний — ${printData?.project_name ?? ''}`}
        onClose={() => setPrintData(null)}
        width="max-w-5xl"
        footer={
          <>
            <Button onClick={() => setPrintData(null)}>Закрыть</Button>
            <Button onClick={() => {
              if (printData) downloadPdf(`/comments/project/${printData.project_id}/print-pdf`, `Comments_project_${printData.project_id}.pdf`);
            }}>Скачать PDF</Button>
            <Button variant="primary" onClick={() => window.print()}>Печать</Button>
          </>
        }
      >
        {printData && <PrintFormG4 data={printData} />}
      </Modal>
    </div>
  );
}

function PrintFormG4({ data }: { data: CommentPrintForm }) {
  return (
    <div className="print-area text-sm">
      <div className="text-center mb-4">
        <div className="text-xs uppercase tracking-wider">ООО «ЭталонПроект»</div>
        <h2 className="text-lg font-semibold mt-2">Сводная ведомость устранения замечаний</h2>
        <div className="text-xs mt-1">
          {data.project_name} · Заказчик: {data.customer_name}
        </div>
      </div>
      <table className="data-table">
        <thead>
          <tr>
            <th>Источник</th>
            <th>Текст замечания</th>
            <th>Исполнитель</th>
            <th>Срок устранения</th>
            <th>Статус</th>
            <th>Дата закрытия</th>
          </tr>
        </thead>
        <tbody>
          {data.rows.map((r) => (
            <tr key={r.comment_id}>
              <td className="whitespace-nowrap">{commentSourceLabel(r.comment_source)}</td>
              <td className="whitespace-pre-line">{r.comment_text}</td>
              <td>{r.full_name ?? '—'}</td>
              <td className="whitespace-nowrap">{formatDate(r.deadline_date)}</td>
              <td>{r.status_name}</td>
              <td className="whitespace-nowrap">{formatDate(r.close_date)}</td>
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
