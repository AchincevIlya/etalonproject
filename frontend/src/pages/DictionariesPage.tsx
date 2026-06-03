/**
 * Страница «Справочники» — единый интерфейс для всех справочных таблиц.
 *
 * Включает 10 справочников:
 * customers, departments, project_sections, section_dependencies,
 * document_statuses, comment_statuses, normative_documents,
 * work_types, work_statuses.
 * (Сотрудники — отдельная страница /employees.)
 *
 * Чтение — все авторизованные; запись — только admin.
 */
import { useEffect, useState, useMemo } from 'react';
import {
  customersApi, departmentsApi, projectSectionsApi, sectionDependenciesApi,
  documentStatusesApi, commentStatusesApi, normativeDocumentsApi,
  workTypesApi, workStatusesApi,
} from '../api';
import type {
  Paginated, ProjectSection,
} from '../types';
import { useAuth } from '../hooks/useAuth';
import {
  PageHeader, Spinner, ErrorBanner, Pagination, Modal,
} from '../components/UI';
import { Button, Input, Select, Textarea } from '../components/Form';
import { extractError } from '../api/client';


// ============ Описание поля справочника ============

interface FieldConfig {
  /** Имя поля в API/БД */
  name: string;
  /** Подпись в форме и заголовок столбца */
  label: string;
  /** Тип ввода */
  type?: 'text' | 'number' | 'textarea' | 'fk';
  /** Для type='fk' — куда тянуть справочник */
  fkOptions?: () => Promise<Array<{ value: number; label: string }>>;
  /** Обязательное поле */
  required?: boolean;
  /** Показывать в таблице (по умолчанию true) */
  show?: boolean;
  /** Для number: атрибуты */
  min?: number;
  max?: number;
  /** Колонка-форматтер для таблицы */
  render?: (row: Record<string, unknown>) => string;
}

// API-объект справочника (унифицированный набор методов)
interface DictApi {
  list: (params: Record<string, unknown>) => Promise<Paginated<Record<string, unknown>>>;
  create: (data: Record<string, unknown>) => Promise<Record<string, unknown>>;
  update: (id: number, data: Record<string, unknown>) => Promise<Record<string, unknown>>;
  remove: (id: number) => Promise<unknown>;
}

interface DictConfig {
  code: string;
  title: string;
  description: string;
  api: DictApi;
  pk: string; // имя поля первичного ключа
  fields: FieldConfig[];
  /** updateBlocked=true означает, что PATCH не реализован на backend (только Create/Delete) */
  updateBlocked?: boolean;
}

// ============ Загрузчики FK-опций ============

let _sectionsCache: Array<{ value: number; label: string }> | null = null;
async function loadSections() {
  if (_sectionsCache) return _sectionsCache;
  const r = await projectSectionsApi.list({ page_size: 200 });
  _sectionsCache = r.items.map((s: ProjectSection) => ({
    value: s.section_id,
    label: `${s.section_code} — ${s.section_name}`,
  }));
  return _sectionsCache;
}

// ============ Конфигурации справочников ============

const DICTS: DictConfig[] = [
  {
    code: 'customers',
    title: 'Заказчики',
    description: 'Перечень заказчиков и контрагентов',
    api: customersApi as unknown as DictApi,
    pk: 'customer_id',
    fields: [
      { name: 'customer_name', label: 'Наименование', required: true },
      { name: 'contact_person', label: 'Контактное лицо' },
      { name: 'contact_phone', label: 'Телефон' },
      { name: 'contact_email', label: 'Email' },
      { name: 'inn', label: 'ИНН' },
      { name: 'address', label: 'Адрес', type: 'textarea', show: false },
    ],
  },
  {
    code: 'departments',
    title: 'Подразделения',
    description: 'Структурные подразделения организации',
    api: departmentsApi as unknown as DictApi,
    pk: 'department_id',
    fields: [
      { name: 'department_code', label: 'Код' },
      { name: 'department_name', label: 'Наименование', required: true },
      { name: 'description', label: 'Описание', type: 'textarea', show: false },
    ],
  },
  {
    code: 'project_sections',
    title: 'Проектные разделы',
    description: 'Разделы проектной документации (АР, КР, ИОС, ...)',
    api: projectSectionsApi as unknown as DictApi,
    pk: 'section_id',
    fields: [
      { name: 'section_code', label: 'Шифр', required: true },
      { name: 'section_name', label: 'Наименование', required: true },
      { name: 'normative_duration_days', label: 'Нормативная длительность, дн', type: 'number', min: 1 },
      { name: 'description', label: 'Описание', type: 'textarea', show: false },
    ],
  },
  {
    code: 'section_dependencies',
    title: 'Зависимости разделов',
    description: 'Зависимости между разделами проектной документации',
    api: sectionDependenciesApi as unknown as DictApi,
    pk: 'dependency_id',
    updateBlocked: true,  // только Create/Delete по backend (нет update_schema)
    fields: [
      { name: 'section_id', label: 'Раздел', type: 'fk', fkOptions: loadSections, required: true },
      { name: 'depends_on_section_id', label: 'Зависит от', type: 'fk', fkOptions: loadSections, required: true },
      { name: 'description', label: 'Описание', type: 'textarea', show: false },
    ],
  },
  {
    code: 'document_statuses',
    title: 'Статусы документов',
    description: 'Статусы документов и проектных решений',
    api: documentStatusesApi as unknown as DictApi,
    pk: 'status_id',
    updateBlocked: true,
    fields: [
      { name: 'status_code', label: 'Код', required: true },
      { name: 'status_name', label: 'Наименование', required: true },
      { name: 'sort_order', label: 'Порядок', type: 'number' },
    ],
  },
  {
    code: 'comment_statuses',
    title: 'Статусы замечаний',
    description: 'Статусы устранения замечаний',
    api: commentStatusesApi as unknown as DictApi,
    pk: 'status_id',
    updateBlocked: true,
    fields: [
      { name: 'status_code', label: 'Код', required: true },
      { name: 'status_name', label: 'Наименование', required: true },
      { name: 'sort_order', label: 'Порядок', type: 'number' },
    ],
  },
  {
    code: 'work_statuses',
    title: 'Статусы работ',
    description: 'Статусы выполнения проектных работ',
    api: workStatusesApi as unknown as DictApi,
    pk: 'status_id',
    updateBlocked: true,
    fields: [
      { name: 'status_code', label: 'Код', required: true },
      { name: 'status_name', label: 'Наименование', required: true },
      { name: 'sort_order', label: 'Порядок', type: 'number' },
    ],
  },
  {
    code: 'normative_documents',
    title: 'Нормативные документы',
    description: 'Нормативные документы (СП, ГОСТ, СНиП)',
    api: normativeDocumentsApi as unknown as DictApi,
    pk: 'norm_id',
    updateBlocked: true,
    fields: [
      { name: 'norm_code', label: 'Шифр', required: true },
      { name: 'norm_name', label: 'Наименование', required: true },
      { name: 'approval_year', label: 'Год', type: 'number', min: 1900, max: 2100 },
    ],
  },
  {
    code: 'work_types',
    title: 'Типы работ',
    description: 'Виды проектных работ',
    api: workTypesApi as unknown as DictApi,
    pk: 'work_type_id',
    updateBlocked: true,
    fields: [
      { name: 'work_type_name', label: 'Наименование', required: true },
      { name: 'description', label: 'Описание', type: 'textarea', show: false },
    ],
  },
];


// ============ Основной компонент страницы ============

export default function DictionariesPage() {
  const { hasRole } = useAuth();
  // Управление справочниками доступно только администратору
  const canEdit = hasRole('admin');

  const [activeCode, setActiveCode] = useState<string>(DICTS[0].code);
  const active = useMemo(() => DICTS.find((d) => d.code === activeCode)!, [activeCode]);

  return (
    <div>
      <PageHeader
        title="Справочники"
        subtitle="Условно-постоянная информация системы"
      />

      <div className="flex gap-6">
        {/* --- Меню справочников слева --- */}
        <aside className="w-60 flex-shrink-0">
          <div className="panel">
            <div className="panel-body p-0">
              <nav>
                {DICTS.map((d) => (
                  <button
                    key={d.code}
                    onClick={() => setActiveCode(d.code)}
                    className={`block w-full text-left px-3 py-2 text-sm border-b border-slate-200 last:border-b-0 ${
                      d.code === activeCode
                        ? 'bg-accent/10 text-accent font-medium'
                        : 'hover:bg-slate-50'
                    }`}
                  >
                    {d.title}
                  </button>
                ))}
              </nav>
            </div>
          </div>
        </aside>

        {/* --- Содержимое справочника справа --- */}
        <div className="flex-1 min-w-0">
          <DictionaryView dict={active} canEdit={canEdit} key={active.code} />
        </div>
      </div>
    </div>
  );
}


// ============ Универсальный рендер одного справочника ============

interface DictionaryViewProps {
  dict: DictConfig;
  canEdit: boolean;
}

function DictionaryView({ dict, canEdit }: DictionaryViewProps) {
  const [items, setItems] = useState<Array<Record<string, unknown>>>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reload = async () => {
    setLoading(true);
    setError(null);
    try {
      const r = await dict.api.list({ page, page_size: 100 });
      setItems(r.items);
      setTotal(r.total);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { reload(); /* eslint-disable-next-line */ }, [dict.code, page]);

  // Подгружаем FK-опции для всех FK-полей
  const [fkOptions, setFkOptions] = useState<Record<string, Array<{ value: number; label: string }>>>({});
  useEffect(() => {
    const fkFields = dict.fields.filter((f) => f.type === 'fk' && f.fkOptions);
    Promise.all(
      fkFields.map(async (f) => ({ name: f.name, opts: await f.fkOptions!() })),
    ).then((arr) => {
      const map: Record<string, Array<{ value: number; label: string }>> = {};
      arr.forEach((x) => { map[x.name] = x.opts; });
      setFkOptions(map);
    });
  }, [dict.code]);

  // ---- Модал ----
  const [editOpen, setEditOpen] = useState(false);
  const [editingItem, setEditingItem] = useState<Record<string, unknown> | null>(null);
  const [form, setForm] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);

  const openCreate = () => {
    setEditingItem(null);
    const empty: Record<string, string> = {};
    dict.fields.forEach((f) => { empty[f.name] = ''; });
    setForm(empty);
    setSubmitError(null);
    setEditOpen(true);
  };

  const openEdit = (row: Record<string, unknown>) => {
    setEditingItem(row);
    const filled: Record<string, string> = {};
    dict.fields.forEach((f) => {
      const v = row[f.name];
      filled[f.name] = v == null ? '' : String(v);
    });
    setForm(filled);
    setSubmitError(null);
    setEditOpen(true);
  };

  const save = async () => {
    setSubmitError(null);
    try {
      const payload: Record<string, unknown> = {};
      dict.fields.forEach((f) => {
        const raw = form[f.name];
        if (raw === '' || raw === undefined) {
          payload[f.name] = null;
        } else if (f.type === 'number' || f.type === 'fk') {
          payload[f.name] = Number(raw);
        } else {
          payload[f.name] = raw;
        }
      });
      if (editingItem) {
        await dict.api.update(editingItem[dict.pk] as number, payload);
      } else {
        await dict.api.create(payload);
      }
      setEditOpen(false);
      reload();
    } catch (err) {
      setSubmitError(extractError(err));
    }
  };

  const remove = async (row: Record<string, unknown>) => {
    if (!confirm('Удалить запись?')) return;
    try {
      await dict.api.remove(row[dict.pk] as number);
      reload();
    } catch (err) {
      alert(extractError(err));
    }
  };

  // Поля для отображения в таблице
  const tableFields = dict.fields.filter((f) => f.show !== false);

  return (
    <>
      <div className="flex items-center justify-between mb-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-800">{dict.title}</h2>
          <p className="text-xs text-slate-500">{dict.description}</p>
        </div>
        {canEdit && (
          <Button variant="primary" onClick={openCreate}>+ Запись</Button>
        )}
      </div>

      <div className="panel">
        <div className="panel-body p-0">
          <ErrorBanner message={error} />
          {loading ? <Spinner /> : (
            <table className="data-table">
              <thead>
                <tr>
                  <th className="w-16">ID</th>
                  {tableFields.map((f) => (
                    <th key={f.name}>{f.label}</th>
                  ))}
                  {canEdit && <th className="text-right">Действия</th>}
                </tr>
              </thead>
              <tbody>
                {items.length === 0 ? (
                  <tr>
                    <td colSpan={tableFields.length + (canEdit ? 2 : 1)}
                        className="text-center text-slate-400 py-8">
                      Нет данных
                    </td>
                  </tr>
                ) : items.map((row) => (
                  <tr key={row[dict.pk] as number}>
                    <td className="text-slate-500">{row[dict.pk] as number}</td>
                    {tableFields.map((f) => (
                      <td key={f.name}>{renderCell(row, f, fkOptions)}</td>
                    ))}
                    {canEdit && (
                      <td className="text-right whitespace-nowrap">
                        {!dict.updateBlocked && (
                          <button className="text-xs text-accent hover:underline mr-2"
                                  onClick={() => openEdit(row)}>Изменить</button>
                        )}
                        <button className="text-xs text-statusErr hover:underline"
                                onClick={() => remove(row)}>Удалить</button>
                      </td>
                    )}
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
        title={editingItem ? `Редактирование: ${dict.title}` : `Добавить: ${dict.title}`}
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
        {dict.fields.map((f) => {
          const value = form[f.name] ?? '';
          const onChange = (v: string) => setForm({ ...form, [f.name]: v });
          if (f.type === 'fk') {
            return (
              <Select
                key={f.name}
                label={`${f.label}${f.required ? ' *' : ''}`}
                value={value}
                onChange={(e) => onChange(e.target.value)}
                placeholder="— выберите —"
                options={fkOptions[f.name] ?? []}
              />
            );
          }
          if (f.type === 'textarea') {
            return (
              <Textarea
                key={f.name}
                label={`${f.label}${f.required ? ' *' : ''}`}
                rows={3}
                value={value}
                onChange={(e) => onChange(e.target.value)}
              />
            );
          }
          return (
            <Input
              key={f.name}
              label={`${f.label}${f.required ? ' *' : ''}`}
              type={f.type ?? 'text'}
              min={f.min}
              max={f.max}
              value={value}
              onChange={(e) => onChange(e.target.value)}
            />
          );
        })}
      </Modal>
    </>
  );
}

function renderCell(
  row: Record<string, unknown>,
  field: FieldConfig,
  fkOptions: Record<string, Array<{ value: number; label: string }>>,
): string {
  if (field.render) return field.render(row);
  const v = row[field.name];
  if (v == null || v === '') return '—';
  if (field.type === 'fk') {
    const opts = fkOptions[field.name] ?? [];
    const found = opts.find((o) => o.value === Number(v));
    return found?.label ?? String(v);
  }
  return String(v);
}
