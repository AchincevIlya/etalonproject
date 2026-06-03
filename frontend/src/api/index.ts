/**
 * Типизированные методы доступа к API backend.
 * Сгруппированы по разделам интерфейса (соответствуют роутерам FastAPI).
 */
import { apiClient } from './client';
import type {
  Paginated, MessageResponse,
  TokenResponse, UserMe, User, Role, AuthLog,
  Customer, Department, Employee, ProjectSection, SectionDependency,
  StatusDict, NormativeDocument, WorkType,
  Project, ProjectDetailed,
  TechnicalTask, TechnicalTaskPrintForm,
  ProjectSchedule, SchedulePrintForm,
  ScheduleOptimizeRequest, ScheduleOptimizeResponse,
  ProjectDecision, DecisionPrintForm,
  ProjectComment, CommentPrintForm, TransferCommentsResponse,
} from '../types';

type Query = Record<string, string | number | boolean | undefined | null>;

function cleanParams(params?: Query): Query | undefined {
  if (!params) return undefined;
  const out: Query = {};
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') out[k] = v;
  }
  return out;
}

// ============ Auth ============

export const authApi = {
  login: (username: string, password: string) =>
    apiClient.post<TokenResponse>('/auth/login', { username, password }).then((r) => r.data),
  logout: () =>
    apiClient.post<MessageResponse>('/auth/logout').then((r) => r.data),
  me: () =>
    apiClient.get<UserMe>('/auth/me').then((r) => r.data),
  logs: (page = 1, page_size = 50) =>
    apiClient.get<Paginated<AuthLog>>('/auth/logs', { params: { page, page_size } }).then((r) => r.data),
};

// ============ Users ============

export const usersApi = {
  list: (params?: Query) =>
    apiClient.get<Paginated<User>>('/users/', { params: cleanParams(params) }).then((r) => r.data),
  get: (id: number) =>
    apiClient.get<User>(`/users/${id}`).then((r) => r.data),
  create: (data: Record<string, unknown>) =>
    apiClient.post<User>('/users/', data).then((r) => r.data),
  update: (id: number, data: Record<string, unknown>) =>
    apiClient.patch<User>(`/users/${id}`, data).then((r) => r.data),
  remove: (id: number) =>
    apiClient.delete<MessageResponse>(`/users/${id}`).then((r) => r.data),
  roles: () =>
    apiClient.get<Role[]>('/users/roles/list').then((r) => r.data),
};

// ============ Generic factory для справочников ============

function makeCrud<T>(prefix: string) {
  return {
    list: (params?: Query) =>
      apiClient.get<Paginated<T>>(`${prefix}/`, { params: cleanParams(params) }).then((r) => r.data),
    get: (id: number) =>
      apiClient.get<T>(`${prefix}/${id}`).then((r) => r.data),
    create: (data: Record<string, unknown>) =>
      apiClient.post<T>(`${prefix}/`, data).then((r) => r.data),
    update: (id: number, data: Record<string, unknown>) =>
      apiClient.patch<T>(`${prefix}/${id}`, data).then((r) => r.data),
    remove: (id: number) =>
      apiClient.delete<MessageResponse>(`${prefix}/${id}`).then((r) => r.data),
  };
}

// ============ Справочники ============

export const customersApi = makeCrud<Customer>('/customers');
export const departmentsApi = makeCrud<Department>('/departments');
export const employeesApi = makeCrud<Employee>('/employees');
export const projectSectionsApi = makeCrud<ProjectSection>('/project-sections');
export const sectionDependenciesApi = makeCrud<SectionDependency>('/section-dependencies');
export const documentStatusesApi = makeCrud<StatusDict>('/document-statuses');
export const commentStatusesApi = makeCrud<StatusDict>('/comment-statuses');
export const normativeDocumentsApi = makeCrud<NormativeDocument>('/normative-documents');
export const workTypesApi = makeCrud<WorkType>('/work-types');
export const workStatusesApi = makeCrud<StatusDict>('/work-statuses');

// ============ Проекты ============

export const projectsApi = {
  ...makeCrud<Project>('/projects'),
  get: (id: number) =>
    apiClient.get<ProjectDetailed>(`/projects/${id}`).then((r) => r.data),
  changeStatus: (id: number, new_status: string) =>
    apiClient.patch<Project>(`/projects/${id}/status`, { new_status }).then((r) => r.data),
};

// ============ Технические задания ============

export const technicalTasksApi = {
  ...makeCrud<TechnicalTask>('/technical-tasks'),
  printForm: (id: number) =>
    apiClient.get<TechnicalTaskPrintForm>(`/technical-tasks/${id}/print-form`).then((r) => r.data),
};

// ============ Календарные планы ============

export const schedulesApi = {
  ...makeCrud<ProjectSchedule>('/schedules'),
  optimize: (data: ScheduleOptimizeRequest) =>
    apiClient.post<ScheduleOptimizeResponse>('/schedules/optimize', data).then((r) => r.data),
  printForm: (projectId: number) =>
    apiClient.get<SchedulePrintForm>(`/schedules/project/${projectId}/print-form`).then((r) => r.data),
};

// ============ Ведомость проектных решений ============

export const decisionsApi = {
  ...makeCrud<ProjectDecision>('/decisions'),
  approve: (id: number, data: { approval_status: number; approval_date?: string; notes?: string }) =>
    apiClient.patch<ProjectDecision>(`/decisions/${id}/approve`, data).then((r) => r.data),
  printForm: (projectId: number) =>
    apiClient.get<DecisionPrintForm>(`/decisions/project/${projectId}/print-form`).then((r) => r.data),
};

// ============ Сводная ведомость замечаний ============

export const commentsApi = {
  ...makeCrud<ProjectComment>('/comments'),
  transfer: (project_id: number, sources?: string[]) =>
    apiClient.post<TransferCommentsResponse>('/comments/transfer', { project_id, sources }).then((r) => r.data),
  close: (id: number, data: { close_date: string }) =>
    apiClient.patch<ProjectComment>(`/comments/${id}/close`, data).then((r) => r.data),
  printForm: (projectId: number) =>
    apiClient.get<CommentPrintForm>(`/comments/project/${projectId}/print-form`).then((r) => r.data),
};

// ============ Таблицы входной информации ============

export const customerRequirementsApi = makeCrud('/customer-requirements');
export const urbanDevelopmentPlansApi = makeCrud('/urban-development-plans');
export const technicalConditionsApi = makeCrud('/technical-conditions');
export const architecturalConceptsApi = makeCrud('/architectural-concepts');
export const objectInitialDataApi = makeCrud('/object-initial-data');
export const projectDeadlinesApi = makeCrud('/project-deadlines');
export const employeeWorkloadsApi = makeCrud('/employee-workloads');
export const normativeWorkDurationsApi = makeCrud('/normative-work-durations');
export const documentCheckResultsApi = makeCrud('/document-check-results');
export const customerCommentsApi = makeCrud('/customer-comments');
export const expertCommentsApi = makeCrud('/expert-comments');


// ============ PDF helpers ============
// Скачивание PDF через axios с типом blob

import { apiClient as _apiClient } from './client';

/** Скачать PDF и инициировать сохранение файла в браузере. */
export async function downloadPdf(url: string, suggestedName = 'document.pdf'): Promise<void> {
  const resp = await _apiClient.get(url, { responseType: 'blob' });

  // Берём имя из Content-Disposition, если есть
  let filename = suggestedName;
  const cd = resp.headers['content-disposition'] as string | undefined;
  if (cd) {
    // UTF-8 имя (RFC 6266)
    const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(cd);
    if (utf8) {
      try { filename = decodeURIComponent(utf8[1]); } catch { /* keep fallback */ }
    } else {
      const m = /filename="?([^";]+)"?/i.exec(cd);
      if (m) filename = m[1];
    }
  }

  const blob = new Blob([resp.data as BlobPart], { type: 'application/pdf' });
  const objUrl = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = objUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(objUrl), 1000);
}
