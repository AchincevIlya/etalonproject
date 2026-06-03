/**
 * Страница «Сотрудники» — справочник сотрудников организации.
 * Чтение доступно всем авторизованным, запись — только admin.
 */
import { useEffect, useState } from 'react';
import { employeesApi, departmentsApi } from '../api';
import type { Employee, Department } from '../types';
import { useAuth } from '../hooks/useAuth';
import { usePaginatedList } from '../hooks/usePaginatedList';
import {
  PageHeader, Spinner, ErrorBanner, Pagination, Modal,
} from '../components/UI';
import { Button, Input, Select } from '../components/Form';
import { formatDate, dateForInput } from '../utils/format';
import { extractError } from '../api/client';

interface EmpForm {
  full_name: string;
  position: string;
  department_id: string;
  project_role: string;
  workload: string;
  phone: string;
  email: string;
  hire_date: string;
}

const EMPTY_FORM: EmpForm = {
  full_name: '', position: '', department_id: '', project_role: '',
  workload: '1.0', phone: '', email: '', hire_date: '',
};

export default function EmployeesPage() {
  const { hasRole } = useAuth();
  // Управление сотрудниками доступно только администратору
  const canEdit = hasRole('admin');

  const [search, setSearch] = useState('');
  const [deptFilter, setDeptFilter] = useState('');
  const [departments, setDepartments] = useState<Department[]>([]);

  const list = usePaginatedList<Employee>(
    (p) => employeesApi.list(p),
    { search: search || undefined },
  );

  useEffect(() => {
    departmentsApi.list({ page_size: 100 }).then((r) => setDepartments(r.items));
  }, []);

  const [editOpen, setEditOpen] = useState(false);
  const [editing, setEditing] = useState<Employee | null>(null);
  const [form, setForm] = useState<EmpForm>(EMPTY_FORM);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const openCreate = () => {
    setEditing(null);
    setForm(EMPTY_FORM);
    setSubmitError(null);
    setEditOpen(true);
  };

  const openEdit = (e: Employee) => {
    setEditing(e);
    setForm({
      full_name: e.full_name,
      position: e.position ?? '',
      department_id: e.department_id ? String(e.department_id) : '',
      project_role: e.project_role ?? '',
      workload: e.workload != null ? String(e.workload) : '1.0',
      phone: e.phone ?? '',
      email: e.email ?? '',
      hire_date: dateForInput(e.hire_date),
    });
    setSubmitError(null);
    setEditOpen(true);
  };

  const save = async () => {
    setSubmitError(null);
    try {
      const payload: Record<string, unknown> = {
        full_name: form.full_name,
        position: form.position || null,
        department_id: form.department_id ? Number(form.department_id) : null,
        project_role: form.project_role || null,
        workload: form.workload ? Number(form.workload) : null,
        phone: form.phone || null,
        email: form.email || null,
        hire_date: form.hire_date || null,
      };
      if (editing) await employeesApi.update(editing.employee_id, payload);
      else await employeesApi.create(payload);
      setEditOpen(false);
      list.reload();
    } catch (err) {
      setSubmitError(extractError(err));
    }
  };

  const remove = async (e: Employee) => {
    if (!confirm(`Удалить сотрудника «${e.full_name}»?`)) return;
    try {
      await employeesApi.remove(e.employee_id);
      list.reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  // Локальная фильтрация по подразделению (без отдельного query — для простоты)
  const filtered = deptFilter
    ? list.items.filter((e) => e.department_id === Number(deptFilter))
    : list.items;

  return (
    <div>
      <PageHeader
        title="Сотрудники"
        subtitle="Перечень сотрудников организации"
        actions={canEdit && <Button variant="primary" onClick={openCreate}>+ Сотрудник</Button>}
      />

      <div className="panel mb-4">
        <div className="panel-body flex gap-3 items-end flex-wrap">
          <div className="flex-1 min-w-[220px]">
            <label className="form-label">Поиск</label>
            <input
              className="form-input"
              placeholder="ФИО, должность или роль..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="min-w-[220px]">
            <label className="form-label">Подразделение</label>
            <select
              className="form-select"
              value={deptFilter}
              onChange={(e) => setDeptFilter(e.target.value)}
            >
              <option value="">Все</option>
              {departments.map((d) => (
                <option key={d.department_id} value={d.department_id}>
                  {d.department_name}
                </option>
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
                  <th>ФИО</th>
                  <th>Должность</th>
                  <th>Подразделение</th>
                  <th>Роль в проекте</th>
                  <th>Загрузка q</th>
                  <th>Контакты</th>
                  <th>Дата приёма</th>
                  {canEdit && <th className="text-right">Действия</th>}
                </tr>
              </thead>
              <tbody>
                {filtered.length === 0 ? (
                  <tr>
                    <td colSpan={canEdit ? 8 : 7} className="text-center text-slate-400 py-8">
                      Нет данных
                    </td>
                  </tr>
                ) : filtered.map((e) => (
                  <tr key={e.employee_id}>
                    <td className="font-medium">{e.full_name}</td>
                    <td>{e.position ?? '—'}</td>
                    <td>{e.department?.department_name ?? '—'}</td>
                    <td className="text-slate-600">{e.project_role ?? '—'}</td>
                    <td>{e.workload ?? '—'}</td>
                    <td className="text-xs text-slate-600">
                      {e.email && <div>{e.email}</div>}
                      {e.phone && <div>{e.phone}</div>}
                      {!e.email && !e.phone && '—'}
                    </td>
                    <td className="whitespace-nowrap">{formatDate(e.hire_date)}</td>
                    {canEdit && (
                      <td className="text-right whitespace-nowrap">
                        <button className="text-xs text-accent hover:underline mr-2"
                                onClick={() => openEdit(e)}>Изменить</button>
                        <button className="text-xs text-statusErr hover:underline"
                                onClick={() => remove(e)}>Удалить</button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div className="px-4 pb-3">
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total}
                        onChange={list.setPage} />
          </div>
        </div>
      </div>

      {/* --- Модал --- */}
      <Modal
        open={editOpen}
        title={editing ? `Редактирование: ${editing.full_name}` : 'Новый сотрудник'}
        onClose={() => setEditOpen(false)}
        width="max-w-2xl"
        footer={
          <>
            <Button onClick={() => setEditOpen(false)}>Отмена</Button>
            <Button variant="primary" onClick={save}>Сохранить</Button>
          </>
        }
      >
        <ErrorBanner message={submitError} />
        <Input label="ФИО *" value={form.full_name}
               onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        <div className="grid grid-cols-2 gap-3">
          <Input label="Должность" value={form.position}
                 onChange={(e) => setForm({ ...form, position: e.target.value })} />
          <Select
            label="Подразделение"
            value={form.department_id}
            onChange={(e) => setForm({ ...form, department_id: e.target.value })}
            placeholder="— не задано —"
            options={departments.map((d) => ({ value: d.department_id, label: d.department_name }))}
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Input label="Роль в проекте" value={form.project_role}
                 onChange={(e) => setForm({ ...form, project_role: e.target.value })} />
          <Input label="Коэффициент загрузки" type="number" step="0.05" min="0" max="10"
                 value={form.workload}
                 onChange={(e) => setForm({ ...form, workload: e.target.value })} />
        </div>
        <div className="grid grid-cols-3 gap-3">
          <Input label="Телефон" value={form.phone}
                 onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          <Input label="Email" type="email" value={form.email}
                 onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <Input label="Дата приёма" type="date" value={form.hire_date}
                 onChange={(e) => setForm({ ...form, hire_date: e.target.value })} />
        </div>
      </Modal>
    </div>
  );
}
