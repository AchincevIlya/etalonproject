/**
 * Страница «Администрирование» (доступ только admin):
 * - Управление пользователями: CRUD users
 * - Журнал входов (auth_logs)
 *
 * Доступ к самой странице защищён в App.tsx через RequireRole.
 */
import { useEffect, useState } from 'react';
import { usersApi, authApi, employeesApi } from '../api';
import type { User, Role, Employee, AuthLog } from '../types';
import { usePaginatedList } from '../hooks/usePaginatedList';
import {
  PageHeader, Spinner, ErrorBanner, Pagination, Modal, StatusBadge,
} from '../components/UI';
import { Button, Input, Select } from '../components/Form';
import { formatDateTime } from '../utils/format';
import { extractError } from '../api/client';
import { useAuth } from '../hooks/useAuth';

type Tab = 'users' | 'logs';

export default function AdministrationPage() {
  const [tab, setTab] = useState<Tab>('users');

  return (
    <div>
      <PageHeader
        title="Администрирование"
        subtitle="Управление учётными записями и журнал событий"
      />
      <div className="flex border-b border-slate-300 mb-4 text-sm">
        <button
          className={`px-4 py-2 -mb-px ${
            tab === 'users'
              ? 'border-b-2 border-accent text-accent font-medium'
              : 'text-slate-600 hover:text-slate-800'
          }`}
          onClick={() => setTab('users')}
        >
          Пользователи
        </button>
        <button
          className={`px-4 py-2 -mb-px ${
            tab === 'logs'
              ? 'border-b-2 border-accent text-accent font-medium'
              : 'text-slate-600 hover:text-slate-800'
          }`}
          onClick={() => setTab('logs')}
        >
          Журнал входов
        </button>
      </div>

      {tab === 'users' ? <UsersTab /> : <LogsTab />}
    </div>
  );
}


// =========================================================================
// Вкладка «Пользователи»
// =========================================================================

interface UserForm {
  username: string;
  password: string;
  full_name: string;
  email: string;
  role_id: string;
  employee_id: string;
  is_active: boolean;
}

const EMPTY_USER_FORM: UserForm = {
  username: '', password: '', full_name: '', email: '',
  role_id: '', employee_id: '', is_active: true,
};

function UsersTab() {
  const { user: currentUser } = useAuth();
  const [search, setSearch] = useState('');
  const list = usePaginatedList<User>(
    (p) => usersApi.list(p),
    { search: search || undefined },
  );

  const [roles, setRoles] = useState<Role[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);

  useEffect(() => {
    usersApi.roles().then(setRoles);
    employeesApi.list({ page_size: 200 }).then((r) => setEmployees(r.items));
  }, []);

  const [editOpen, setEditOpen] = useState(false);
  const [editing, setEditing] = useState<User | null>(null);
  const [form, setForm] = useState<UserForm>(EMPTY_USER_FORM);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const openCreate = () => {
    setEditing(null);
    setForm({
      ...EMPTY_USER_FORM,
      role_id: roles[0] ? String(roles[0].role_id) : '',
    });
    setSubmitError(null);
    setEditOpen(true);
  };

  const openEdit = (u: User) => {
    setEditing(u);
    setForm({
      username: u.username,
      password: '', // не показываем существующий пароль
      full_name: u.full_name,
      email: u.email ?? '',
      role_id: String(u.role_id),
      employee_id: u.employee_id ? String(u.employee_id) : '',
      is_active: u.is_active,
    });
    setSubmitError(null);
    setEditOpen(true);
  };

  const save = async () => {
    setSubmitError(null);
    try {
      if (editing) {
        // PATCH — пароль и username не отправляем, если не меняли
        const payload: Record<string, unknown> = {
          full_name: form.full_name,
          email: form.email || null,
          role_id: Number(form.role_id),
          employee_id: form.employee_id ? Number(form.employee_id) : null,
          is_active: form.is_active,
        };
        if (form.password) payload.password = form.password;
        await usersApi.update(editing.user_id, payload);
      } else {
        // POST
        const payload: Record<string, unknown> = {
          username: form.username,
          password: form.password,
          full_name: form.full_name,
          email: form.email || null,
          role_id: Number(form.role_id),
          employee_id: form.employee_id ? Number(form.employee_id) : null,
          is_active: form.is_active,
        };
        await usersApi.create(payload);
      }
      setEditOpen(false);
      list.reload();
    } catch (err) {
      setSubmitError(extractError(err));
    }
  };

  const remove = async (u: User) => {
    if (!confirm(`Удалить пользователя «${u.username}»?`)) return;
    try {
      await usersApi.remove(u.user_id);
      list.reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  return (
    <div>
      <div className="panel mb-4">
        <div className="panel-body flex gap-3 items-end">
          <div className="flex-1">
            <label className="form-label">Поиск</label>
            <input
              className="form-input"
              placeholder="Логин или ФИО..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <Button variant="primary" onClick={openCreate}>+ Пользователь</Button>
        </div>
      </div>

      <div className="panel">
        <div className="panel-body p-0">
          <ErrorBanner message={list.error} />
          {list.loading ? <Spinner /> : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Логин</th>
                  <th>ФИО</th>
                  <th>Email</th>
                  <th>Роль</th>
                  <th>Активен</th>
                  <th className="text-right">Действия</th>
                </tr>
              </thead>
              <tbody>
                {list.items.length === 0 ? (
                  <tr><td colSpan={7} className="text-center text-slate-400 py-8">Нет данных</td></tr>
                ) : list.items.map((u) => (
                  <tr key={u.user_id}>
                    <td className="text-slate-500">{u.user_id}</td>
                    <td className="font-medium">{u.username}</td>
                    <td>{u.full_name}</td>
                    <td className="text-slate-600">{u.email ?? '—'}</td>
                    <td><StatusBadge status={u.role?.role_name ?? '—'} /></td>
                    <td>
                      <span className={`badge ${u.is_active ? 'bg-green-100 text-statusOk' : 'bg-red-100 text-statusErr'}`}>
                        {u.is_active ? 'Да' : 'Нет'}
                      </span>
                    </td>
                    <td className="text-right whitespace-nowrap">
                      <button className="text-xs text-accent hover:underline mr-2"
                              onClick={() => openEdit(u)}>Изменить</button>
                      {u.user_id !== currentUser?.user_id && (
                        <button className="text-xs text-statusErr hover:underline"
                                onClick={() => remove(u)}>Удалить</button>
                      )}
                    </td>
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

      <Modal
        open={editOpen}
        title={editing ? `Редактирование: ${editing.username}` : 'Новый пользователь'}
        onClose={() => setEditOpen(false)}
        width="max-w-xl"
        footer={
          <>
            <Button onClick={() => setEditOpen(false)}>Отмена</Button>
            <Button variant="primary" onClick={save}>Сохранить</Button>
          </>
        }
      >
        <ErrorBanner message={submitError} />
        <div className="grid grid-cols-2 gap-3">
          <Input
            label="Логин *"
            value={form.username}
            onChange={(e) => setForm({ ...form, username: e.target.value })}
            disabled={editing !== null}
          />
          <Input
            label={editing ? 'Новый пароль (оставьте пустым, чтобы не менять)' : 'Пароль *'}
            type="password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
          />
        </div>
        <Input
          label="ФИО *"
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
        />
        <Input
          label="Email"
          type="email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
        />
        <div className="grid grid-cols-2 gap-3">
          <Select
            label="Роль *"
            value={form.role_id}
            onChange={(e) => setForm({ ...form, role_id: e.target.value })}
            options={roles.map((r) => ({ value: r.role_id, label: r.role_name }))}
          />
          <Select
            label="Связь с сотрудником"
            value={form.employee_id}
            onChange={(e) => setForm({ ...form, employee_id: e.target.value })}
            placeholder="— не задана —"
            options={employees.map((e) => ({ value: e.employee_id, label: e.full_name }))}
          />
        </div>
        <div className="form-group">
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={form.is_active}
              onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
            />
            Учётная запись активна
          </label>
        </div>
      </Modal>
    </div>
  );
}


// =========================================================================
// Вкладка «Журнал входов»
// =========================================================================

function LogsTab() {
  const [items, setItems] = useState<AuthLog[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reload = async () => {
    setLoading(true);
    setError(null);
    try {
      const r = await authApi.logs(page, 50);
      setItems(r.items);
      setTotal(r.total);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { reload(); /* eslint-disable-next-line */ }, [page]);

  const eventLabel = (t: string) => {
    return {
      login_success: 'Успешный вход',
      login_failed: 'Неудачная попытка',
      logout: 'Выход',
    }[t] ?? t;
  };

  const eventBadge = (t: string) => {
    if (t === 'login_success') return 'bg-green-100 text-statusOk';
    if (t === 'login_failed') return 'bg-red-100 text-statusErr';
    if (t === 'logout') return 'bg-slate-100 text-statusNeutral';
    return 'bg-slate-100 text-statusNeutral';
  };

  return (
    <div className="panel">
      <div className="panel-body p-0">
        <ErrorBanner message={error} />
        {loading ? <Spinner /> : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Время</th>
                <th>Событие</th>
                <th>Пользователь</th>
                <th>IP-адрес</th>
                <th>User-Agent</th>
                <th>Примечание</th>
              </tr>
            </thead>
            <tbody>
              {items.length === 0 ? (
                <tr><td colSpan={6} className="text-center text-slate-400 py-8">Нет записей</td></tr>
              ) : items.map((log) => (
                <tr key={log.log_id}>
                  <td className="whitespace-nowrap text-xs">{formatDateTime(log.event_at)}</td>
                  <td>
                    <span className={`badge ${eventBadge(log.event_type)}`}>
                      {eventLabel(log.event_type)}
                    </span>
                  </td>
                  <td>{log.username_attempt ?? `user_id=${log.user_id ?? '—'}`}</td>
                  <td className="text-xs">{log.ip_address ?? '—'}</td>
                  <td className="text-xs text-slate-500 max-w-xs truncate">{log.user_agent ?? '—'}</td>
                  <td className="text-xs text-slate-600">{log.note ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <div className="px-4 pb-3">
          <Pagination page={page} pageSize={50} total={total} onChange={setPage} />
        </div>
      </div>
    </div>
  );
}
