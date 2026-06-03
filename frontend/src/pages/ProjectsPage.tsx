/**
 * Страница «Проекты»:
 * - Таблица проектов с фильтром по статусу и поиском
 * - Модал создания/редактирования проекта (ГИП/админ)
 * - Смена статуса проекта (Руководитель/админ)
 * - Удаление проекта (ГИП/админ)
 */
import { useEffect, useState } from 'react';
import { projectsApi, customersApi, employeesApi } from '../api';
import type { Project, Customer, Employee } from '../types';
import { useAuth } from '../hooks/useAuth';
import { usePaginatedList } from '../hooks/usePaginatedList';
import {
  PageHeader, Spinner, ErrorBanner, StatusBadge, Pagination, Modal,
} from '../components/UI';
import { Button, Input, Select, Textarea } from '../components/Form';
import {
  formatDate, dateForInput, projectStatusLabel, PROJECT_STATUS_OPTIONS,
} from '../utils/format';
import { extractError } from '../api/client';

interface ProjectFormState {
  project_name: string;
  object_name: string;
  customer_id: string;
  chief_engineer_id: string;
  project_manager_id: string;
  design_start_date: string;
  design_end_date: string;
  project_status: string;
  description: string;
}

const EMPTY_FORM: ProjectFormState = {
  project_name: '', object_name: '', customer_id: '',
  chief_engineer_id: '', project_manager_id: '',
  design_start_date: '', design_end_date: '',
  project_status: 'draft', description: '',
};

export default function ProjectsPage() {
  const { hasRole } = useAuth();
  const canEdit = hasRole('gip_employee');
  const canChangeStatus = hasRole('project_lead');

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  const list = usePaginatedList<Project>(
    (p) => projectsApi.list(p),
    { search: search || undefined, project_status: statusFilter || undefined },
  );

  const [customers, setCustomers] = useState<Customer[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);

  useEffect(() => {
    customersApi.list({ page_size: 200 }).then((r) => setCustomers(r.items));
    employeesApi.list({ page_size: 200 }).then((r) => setEmployees(r.items));
  }, []);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Project | null>(null);
  const [form, setForm] = useState<ProjectFormState>(EMPTY_FORM);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [statusModalFor, setStatusModalFor] = useState<Project | null>(null);
  const [newStatus, setNewStatus] = useState('');

  const openCreate = () => {
    setEditing(null);
    setForm(EMPTY_FORM);
    setSubmitError(null);
    setModalOpen(true);
  };

  const openEdit = (p: Project) => {
    setEditing(p);
    setForm({
      project_name: p.project_name,
      object_name: p.object_name ?? '',
      customer_id: String(p.customer_id),
      chief_engineer_id: p.chief_engineer_id ? String(p.chief_engineer_id) : '',
      project_manager_id: p.project_manager_id ? String(p.project_manager_id) : '',
      design_start_date: dateForInput(p.design_start_date),
      design_end_date: dateForInput(p.design_end_date),
      project_status: p.project_status,
      description: p.description ?? '',
    });
    setSubmitError(null);
    setModalOpen(true);
  };

  const submit = async () => {
    setSubmitting(true);
    setSubmitError(null);
    try {
      const payload: Record<string, unknown> = {
        project_name: form.project_name,
        object_name: form.object_name || null,
        customer_id: Number(form.customer_id),
        chief_engineer_id: form.chief_engineer_id ? Number(form.chief_engineer_id) : null,
        project_manager_id: form.project_manager_id ? Number(form.project_manager_id) : null,
        design_start_date: form.design_start_date || null,
        design_end_date: form.design_end_date || null,
        project_status: form.project_status,
        description: form.description || null,
      };
      if (editing) {
        await projectsApi.update(editing.project_id, payload);
      } else {
        await projectsApi.create(payload);
      }
      setModalOpen(false);
      list.reload();
    } catch (err) {
      setSubmitError(extractError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const remove = async (p: Project) => {
    if (!confirm(`Удалить проект «${p.project_name}»?`)) return;
    try {
      await projectsApi.remove(p.project_id);
      list.reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  const changeStatus = async () => {
    if (!statusModalFor || !newStatus) return;
    try {
      await projectsApi.changeStatus(statusModalFor.project_id, newStatus);
      setStatusModalFor(null);
      list.reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Проекты"
        subtitle="Перечень проектов организации"
        actions={
          canEdit && (
            <Button variant="primary" onClick={openCreate}>+ Новый проект</Button>
          )
        }
      />

      <div className="panel mb-4">
        <div className="panel-body flex gap-3 items-end flex-wrap">
          <div className="flex-1 min-w-[200px]">
            <label className="form-label">Поиск</label>
            <input
              className="form-input"
              placeholder="Наименование проекта или объекта..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="min-w-[200px]">
            <label className="form-label">Статус</label>
            <select
              className="form-select"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">Все</option>
              {PROJECT_STATUS_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div className="panel">
        <div className="panel-body p-0">
          <ErrorBanner message={list.error} />
          {list.loading ? <Spinner /> : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>№</th>
                  <th>Наименование проекта</th>
                  <th>Объект</th>
                  <th>Срок проектирования</th>
                  <th>Статус</th>
                  <th className="text-right">Действия</th>
                </tr>
              </thead>
              <tbody>
                {list.items.length === 0 ? (
                  <tr><td colSpan={6} className="text-center text-slate-400 py-8">Нет проектов</td></tr>
                ) : list.items.map((p) => (
                  <tr key={p.project_id}>
                    <td className="text-slate-500">{p.project_id}</td>
                    <td className="font-medium">{p.project_name}</td>
                    <td className="text-slate-600">{p.object_name ?? '—'}</td>
                    <td className="text-slate-600 whitespace-nowrap">
                      {formatDate(p.design_start_date)} — {formatDate(p.design_end_date)}
                    </td>
                    <td><StatusBadge status={projectStatusLabel(p.project_status)} /></td>
                    <td className="text-right whitespace-nowrap">
                      {canChangeStatus && (
                        <button
                          className="text-xs text-accent hover:underline mr-2"
                          onClick={() => { setStatusModalFor(p); setNewStatus(p.project_status); }}
                        >
                          Статус
                        </button>
                      )}
                      {canEdit && (
                        <>
                          <button className="text-xs text-accent hover:underline mr-2"
                                  onClick={() => openEdit(p)}>Изменить</button>
                          <button className="text-xs text-statusErr hover:underline"
                                  onClick={() => remove(p)}>Удалить</button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div className="px-4 pb-3">
            <Pagination
              page={list.page} pageSize={list.pageSize} total={list.total}
              onChange={list.setPage}
            />
          </div>
        </div>
      </div>

      <Modal
        open={modalOpen}
        title={editing ? 'Редактирование проекта' : 'Новый проект'}
        onClose={() => setModalOpen(false)}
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
        <Input
          label="Наименование проекта *"
          value={form.project_name}
          onChange={(e) => setForm({ ...form, project_name: e.target.value })}
        />
        <Input
          label="Наименование объекта проектирования"
          value={form.object_name}
          onChange={(e) => setForm({ ...form, object_name: e.target.value })}
        />
        <div className="grid grid-cols-2 gap-3">
          <Select
            label="Заказчик *"
            value={form.customer_id}
            onChange={(e) => setForm({ ...form, customer_id: e.target.value })}
            placeholder="— выберите —"
            options={customers.map((c) => ({ value: c.customer_id, label: c.customer_name }))}
          />
          <Select
            label="Статус"
            value={form.project_status}
            onChange={(e) => setForm({ ...form, project_status: e.target.value })}
            options={PROJECT_STATUS_OPTIONS}
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Select
            label="ГИП проекта"
            value={form.chief_engineer_id}
            onChange={(e) => setForm({ ...form, chief_engineer_id: e.target.value })}
            placeholder="— не назначен —"
            options={employees.map((e) => ({ value: e.employee_id, label: e.full_name }))}
          />
          <Select
            label="Руководитель проекта"
            value={form.project_manager_id}
            onChange={(e) => setForm({ ...form, project_manager_id: e.target.value })}
            placeholder="— не назначен —"
            options={employees.map((e) => ({ value: e.employee_id, label: e.full_name }))}
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Input
            label="Дата начала проектирования"
            type="date"
            value={form.design_start_date}
            onChange={(e) => setForm({ ...form, design_start_date: e.target.value })}
          />
          <Input
            label="Дата окончания проектирования"
            type="date"
            value={form.design_end_date}
            onChange={(e) => setForm({ ...form, design_end_date: e.target.value })}
          />
        </div>
        <Textarea
          label="Описание"
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
          rows={3}
        />
      </Modal>

      <Modal
        open={statusModalFor !== null}
        title={`Смена статуса: ${statusModalFor?.project_name ?? ''}`}
        onClose={() => setStatusModalFor(null)}
        width="max-w-md"
        footer={
          <>
            <Button onClick={() => setStatusModalFor(null)}>Отмена</Button>
            <Button variant="primary" onClick={changeStatus}>Применить</Button>
          </>
        }
      >
        <Select
          label="Новый статус"
          value={newStatus}
          onChange={(e) => setNewStatus(e.target.value)}
          options={PROJECT_STATUS_OPTIONS}
        />
      </Modal>
    </div>
  );
}
