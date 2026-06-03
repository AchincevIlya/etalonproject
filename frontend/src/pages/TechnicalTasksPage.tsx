/**
 * Страница «Технические задания».
 */
import { useEffect, useState } from 'react';
import { technicalTasksApi, projectsApi, documentStatusesApi, downloadPdf } from '../api';
import type { TechnicalTask, Project, StatusDict, TechnicalTaskPrintForm } from '../types';
import { useAuth } from '../hooks/useAuth';
import { usePaginatedList } from '../hooks/usePaginatedList';
import {
  PageHeader, Spinner, ErrorBanner, StatusBadge, Pagination, Modal,
} from '../components/UI';
import { Button, Input, Select, Textarea } from '../components/Form';
import { formatDate, dateForInput } from '../utils/format';
import { extractError } from '../api/client';

interface FormState {
  task_number: string;
  task_date: string;
  project_id: string;
  design_deadline: string;
  object_parameters: string;
  engineering_requirements: string;
  special_conditions: string;
  status_id: string;
}

const EMPTY: FormState = {
  task_number: '', task_date: '', project_id: '', design_deadline: '',
  object_parameters: '', engineering_requirements: '', special_conditions: '', status_id: '',
};

export default function TechnicalTasksPage() {
  const { hasRole } = useAuth();
  const canEdit = hasRole('gip_employee');

  const [projectFilter, setProjectFilter] = useState('');
  const list = usePaginatedList<TechnicalTask>(
    (p) => technicalTasksApi.list(p),
    { project_id: projectFilter ? Number(projectFilter) : undefined },
  );

  const [projects, setProjects] = useState<Project[]>([]);
  const [statuses, setStatuses] = useState<StatusDict[]>([]);

  useEffect(() => {
    projectsApi.list({ page_size: 200 }).then((r) => setProjects(r.items));
    documentStatusesApi.list({ page_size: 100 }).then((r) => setStatuses(r.items));
  }, []);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<TechnicalTask | null>(null);
  const [form, setForm] = useState<FormState>(EMPTY);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [printData, setPrintData] = useState<TechnicalTaskPrintForm | null>(null);

  const openCreate = () => {
    setEditing(null);
    setForm({ ...EMPTY, task_date: new Date().toISOString().slice(0, 10) });
    setSubmitError(null);
    setModalOpen(true);
  };

  const openEdit = (t: TechnicalTask) => {
    setEditing(t);
    setForm({
      task_number: t.task_number,
      task_date: dateForInput(t.task_date),
      project_id: String(t.project_id),
      design_deadline: dateForInput(t.design_deadline),
      object_parameters: t.object_parameters ?? '',
      engineering_requirements: t.engineering_requirements ?? '',
      special_conditions: t.special_conditions ?? '',
      status_id: t.status_id ? String(t.status_id) : '',
    });
    setSubmitError(null);
    setModalOpen(true);
  };

  const submit = async () => {
    setSubmitting(true);
    setSubmitError(null);
    try {
      const payload: Record<string, unknown> = {
        task_number: form.task_number,
        task_date: form.task_date || null,
        project_id: Number(form.project_id),
        design_deadline: form.design_deadline || null,
        object_parameters: form.object_parameters || null,
        engineering_requirements: form.engineering_requirements || null,
        special_conditions: form.special_conditions || null,
        status_id: form.status_id ? Number(form.status_id) : null,
      };
      if (editing) {
        await technicalTasksApi.update(editing.technical_task_id, payload);
      } else {
        await technicalTasksApi.create(payload);
      }
      setModalOpen(false);
      list.reload();
    } catch (err) {
      setSubmitError(extractError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const remove = async (t: TechnicalTask) => {
    if (!confirm(`Удалить ТЗ № ${t.task_number}?`)) return;
    try {
      await technicalTasksApi.remove(t.technical_task_id);
      list.reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  const openPrint = async (t: TechnicalTask) => {
    try {
      const data = await technicalTasksApi.printForm(t.technical_task_id);
      setPrintData(data);
    } catch (err) {
      alert(extractError(err));
    }
  };

  const projectName = (pid: number) =>
    projects.find((p) => p.project_id === pid)?.project_name ?? `Проект #${pid}`;

  return (
    <div>
      <PageHeader
        title="Технические задания"
        subtitle="Формирование технических заданий на проектирование"
        actions={canEdit && <Button variant="primary" onClick={openCreate}>+ Новое ТЗ</Button>}
      />

      <div className="panel mb-4">
        <div className="panel-body">
          <Select
            label="Фильтр по проекту"
            value={projectFilter}
            onChange={(e) => setProjectFilter(e.target.value)}
            placeholder="Все проекты"
            options={projects.map((p) => ({ value: p.project_id, label: p.project_name }))}
          />
        </div>
      </div>

      <div className="panel">
        <div className="panel-body p-0">
          <ErrorBanner message={list.error} />
          {list.loading ? <Spinner /> : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>№ ТЗ</th>
                  <th>Дата</th>
                  <th>Проект</th>
                  <th>Срок проектирования</th>
                  <th>Статус</th>
                  <th className="text-right">Действия</th>
                </tr>
              </thead>
              <tbody>
                {list.items.length === 0 ? (
                  <tr><td colSpan={6} className="text-center text-slate-400 py-8">Нет данных</td></tr>
                ) : list.items.map((t) => (
                  <tr key={t.technical_task_id}>
                    <td className="font-medium">{t.task_number}</td>
                    <td className="whitespace-nowrap">{formatDate(t.task_date)}</td>
                    <td>{projectName(t.project_id)}</td>
                    <td className="whitespace-nowrap">{formatDate(t.design_deadline)}</td>
                    <td><StatusBadge status={t.status?.status_name} /></td>
                    <td className="text-right whitespace-nowrap">
                      <button className="text-xs text-accent hover:underline mr-2"
                              onClick={() => openPrint(t)}>Печать</button>
                      {canEdit && (
                        <>
                          <button className="text-xs text-accent hover:underline mr-2"
                                  onClick={() => openEdit(t)}>Изменить</button>
                          <button className="text-xs text-statusErr hover:underline"
                                  onClick={() => remove(t)}>Удалить</button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div className="px-4 pb-3">
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total} onChange={list.setPage} />
          </div>
        </div>
      </div>

      {/* Модал формы ТЗ */}
      <Modal
        open={modalOpen}
        title={editing ? `Редактирование ТЗ № ${editing.task_number}` : 'Новое техническое задание'}
        onClose={() => setModalOpen(false)}
        width="max-w-3xl"
        footer={
          <>
            <Button onClick={() => setModalOpen(false)}>Отмена</Button>
            <Button variant="primary" onClick={submit} disabled={submitting}>
              {submitting ? 'Сохранение...' : 'Сохранить'}
            </Button>
          </>
        }
      >
        <ErrorBanner message={submitError} />
        <div className="grid grid-cols-3 gap-3">
          <Input
            label="№ ТЗ *"
            value={form.task_number}
            onChange={(e) => setForm({ ...form, task_number: e.target.value })}
          />
          <Input
            label="Дата ТЗ"
            type="date"
            value={form.task_date}
            onChange={(e) => setForm({ ...form, task_date: e.target.value })}
          />
          <Select
            label="Статус документа"
            value={form.status_id}
            onChange={(e) => setForm({ ...form, status_id: e.target.value })}
            placeholder="— не задан —"
            options={statuses.map((s) => ({ value: s.status_id, label: s.status_name }))}
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Select
            label="Проект *"
            value={form.project_id}
            onChange={(e) => setForm({ ...form, project_id: e.target.value })}
            placeholder="— выберите —"
            options={projects.map((p) => ({ value: p.project_id, label: p.project_name }))}
            disabled={editing !== null}
          />
          <Input
            label="Срок проектирования"
            type="date"
            value={form.design_deadline}
            onChange={(e) => setForm({ ...form, design_deadline: e.target.value })}
          />
        </div>
        <Textarea
          label="Основные параметры объекта"
          rows={3}
          value={form.object_parameters}
          onChange={(e) => setForm({ ...form, object_parameters: e.target.value })}
        />
        <Textarea
          label="Инженерные требования"
          rows={3}
          value={form.engineering_requirements}
          onChange={(e) => setForm({ ...form, engineering_requirements: e.target.value })}
        />
        <Textarea
          label="Особые условия"
          rows={3}
          value={form.special_conditions}
          onChange={(e) => setForm({ ...form, special_conditions: e.target.value })}
        />
      </Modal>

      {/* Модал печати Г.1 */}
      <Modal
        open={printData !== null}
        title={`Техническое задание на проектирование — ${printData?.task_number ?? ''}`}
        onClose={() => setPrintData(null)}
        width="max-w-4xl"
        footer={
          <>
            <Button onClick={() => setPrintData(null)}>Закрыть</Button>
            <Button onClick={() => {
              if (printData) downloadPdf(`/technical-tasks/${printData.technical_task_id}/print-pdf`, `TT_${printData.task_number}.pdf`);
            }}>Скачать PDF</Button>
            <Button variant="primary" onClick={() => window.print()}>Печать</Button>
          </>
        }
      >
        {printData && <PrintFormG1 data={printData} />}
      </Modal>
    </div>
  );
}

/** Печатная форма Г.1. */
function PrintFormG1({ data }: { data: TechnicalTaskPrintForm }) {
  return (
    <div className="print-area text-sm">
      <div className="text-center mb-6">
        <div className="text-xs uppercase tracking-wider">ООО «ЭталонПроект»</div>
        <h2 className="text-lg font-semibold mt-2">Техническое задание на проектирование</h2>
        <div className="text-xs mt-1">
          № {data.task_number} от {formatDate(data.task_date)}
        </div>
      </div>

      <table className="w-full border-collapse text-sm mb-4">
        <tbody>
          <Row label="Наименование проекта" value={data.project_name} />
          <Row label="Заказчик" value={data.customer_name} />
          <Row label="Срок проектирования" value={formatDate(data.design_deadline)} />
          <Row label="Статус" value={data.status_name ?? '—'} />
        </tbody>
      </table>

      <FieldBlock title="Основные параметры объекта" text={data.object_parameters} />
      <FieldBlock title="Инженерные требования" text={data.engineering_requirements} />
      <FieldBlock title="Особые условия" text={data.special_conditions} />

      <div className="grid grid-cols-2 gap-8 mt-10">
        <SignBlock title="Главный инженер проекта" name={data.chief_engineer_name} />
        <SignBlock title="Руководитель проекта" name={data.project_manager_name} />
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value?: string | null }) {
  return (
    <tr className="border-b border-slate-200">
      <td className="py-2 pr-3 text-slate-500 align-top w-1/3">{label}</td>
      <td className="py-2 font-medium">{value || '—'}</td>
    </tr>
  );
}

function FieldBlock({ title, text }: { title: string; text?: string | null }) {
  return (
    <div className="mb-4">
      <div className="text-xs uppercase tracking-wider text-slate-500 mb-1">{title}</div>
      <div className="border border-slate-200 rounded p-3 whitespace-pre-line min-h-[2.5rem]">
        {text || '—'}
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
