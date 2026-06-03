/**
 * TypeScript-типы, повторяющие Pydantic-схемы backend.
 * Описывают структуры данных backend.
 */

// ============ Общие ============

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface MessageResponse {
  message: string;
  detail?: string | null;
}

// ============ Auth ============

export interface Role {
  role_id: number;
  role_code: string;
  role_name: string;
  description?: string | null;
}

export type RoleCode = 'admin' | 'gip_employee' | 'project_lead';

export interface User {
  user_id: number;
  username: string;
  full_name: string;
  email?: string | null;
  role_id: number;
  employee_id?: number | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  role?: Role | null;
}

export interface UserMe {
  user_id: number;
  username: string;
  full_name: string;
  email?: string | null;
  role_code: string;
  role_name: string;
  employee_id?: number | null;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface AuthLog {
  log_id: number;
  user_id?: number | null;
  username_attempt?: string | null;
  event_type: string;
  event_at: string;
  ip_address?: string | null;
  user_agent?: string | null;
  note?: string | null;
}

// ============ Справочники ============

export interface Customer {
  customer_id: number;
  customer_name: string;
  contact_person?: string | null;
  contact_phone?: string | null;
  contact_email?: string | null;
  address?: string | null;
  inn?: string | null;
  created_at: string;
}

export interface Department {
  department_id: number;
  department_name: string;
  department_code?: string | null;
  description?: string | null;
}

export interface Employee {
  employee_id: number;
  full_name: string;
  position?: string | null;
  department_id?: number | null;
  project_role?: string | null;
  workload?: number | null;
  phone?: string | null;
  email?: string | null;
  hire_date?: string | null;
  department?: Department | null;
}

export interface ProjectSection {
  section_id: number;
  section_code: string;
  section_name: string;
  description?: string | null;
  normative_duration_days?: number | null;
}

export interface SectionDependency {
  dependency_id: number;
  section_id: number;
  depends_on_section_id: number;
  description?: string | null;
}

export interface StatusDict {
  status_id: number;
  status_code: string;
  status_name: string;
  description?: string | null;
  sort_order: number;
}

export interface NormativeDocument {
  norm_id: number;
  norm_code: string;
  norm_name: string;
  approval_year?: number | null;
  description?: string | null;
}

export interface WorkType {
  work_type_id: number;
  work_type_name: string;
  description?: string | null;
}

// ============ Проекты ============

export type ProjectStatus =
  | 'draft' | 'in_progress' | 'on_approval' | 'completed' | 'suspended';

export interface Project {
  project_id: number;
  project_name: string;
  object_name?: string | null;
  customer_id: number;
  design_start_date?: string | null;
  design_end_date?: string | null;
  project_status: string;
  chief_engineer_id?: number | null;
  project_manager_id?: number | null;
  description?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectDetailed extends Project {
  customer?: Customer | null;
  chief_engineer?: Employee | null;
  project_manager?: Employee | null;
}

// ============ Технические задания ============

export interface TechnicalTask {
  technical_task_id: number;
  task_number: string;
  task_date: string;
  project_id: number;
  design_deadline?: string | null;
  object_parameters?: string | null;
  engineering_requirements?: string | null;
  special_conditions?: string | null;
  status_id?: number | null;
  created_by_id?: number | null;
  created_at: string;
  updated_at: string;
  status?: StatusDict | null;
}

export interface TechnicalTaskPrintForm {
  technical_task_id: number;
  task_number: string;
  task_date: string;
  project_name: string;
  customer_name: string;
  design_deadline?: string | null;
  object_parameters?: string | null;
  engineering_requirements?: string | null;
  special_conditions?: string | null;
  chief_engineer_name?: string | null;
  project_manager_name?: string | null;
  status_name?: string | null;
}

// ============ Календарные планы ============

export interface ProjectSchedule {
  schedule_id: number;
  project_id: number;
  technical_task_id?: number | null;
  section_id: number;
  employee_id?: number | null;
  work_type_id?: number | null;
  status_id: number;
  start_date?: string | null;
  end_date?: string | null;
  duration_days?: number | null;
  control_deadline?: string | null;
  priority?: number | null;
  delay_days?: number | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
  section?: ProjectSection | null;
  employee?: Employee | null;
  work_type?: WorkType | null;
  status?: StatusDict | null;
}

export interface ScheduleRowOut {
  schedule_id: number;
  section_name: string;
  full_name?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  duration_days?: number | null;
  status_name: string;
  section_code?: string | null;
  control_deadline?: string | null;
  delay_days?: number | null;
}

export interface SchedulePrintForm {
  project_id: number;
  project_name: string;
  customer_name: string;
  chief_engineer_name?: string | null;
  project_manager_name?: string | null;
  design_start_date?: string | null;
  design_end_date?: string | null;
  rows: ScheduleRowOut[];
}

export interface ScheduleOptimizeRequest {
  project_id: number;
  horizon_start: string;
  alpha?: number;
  beta?: number;
  gamma?: number;
  delta?: number;
  horizon_days?: number;
  apply?: boolean;
}

export interface OptimizedRow {
  schedule_id?: number | null;
  section_id: number;
  section_code: string;
  section_name: string;
  employee_id?: number | null;
  employee_name?: string | null;
  duration_days: number;
  start_date: string;
  end_date: string;
  control_deadline?: string | null;
  delay_days: number;
  priority: number;
}

export interface ScheduleOptimizeResponse {
  project_id: number;
  status: string;
  objective_value?: number | null;
  total_duration_days: number;
  total_delay_days: number;
  weighted_delay: number;
  rows: OptimizedRow[];
  applied: boolean;
  message?: string | null;
}

// ============ Ведомость проектных решений ============

export interface ProjectDecision {
  decision_id: number;
  project_id: number;
  section_id: number;
  employee_id?: number | null;
  approval_status?: number | null;
  decision_text: string;
  notes?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  approval_date?: string | null;
  meets_requirements?: boolean | null;
  created_at: string;
  updated_at: string;
  section?: ProjectSection | null;
  employee?: Employee | null;
  status?: StatusDict | null;
}

export interface DecisionRowOut {
  decision_id: number;
  section_name: string;
  decision_text: string;
  full_name?: string | null;
  status_name?: string | null;
  notes?: string | null;
  section_code?: string | null;
  approval_date?: string | null;
}

export interface DecisionPrintForm {
  project_id: number;
  project_name: string;
  customer_name: string;
  chief_engineer_name?: string | null;
  project_manager_name?: string | null;
  rows: DecisionRowOut[];
}

// ============ Сводная ведомость замечаний ============

export type CommentSource = 'internal_check' | 'customer' | 'expert';

export interface ProjectComment {
  comment_id: number;
  project_id: number;
  section_id?: number | null;
  decision_id?: number | null;
  employee_id?: number | null;
  status_id: number;
  comment_source: string;
  comment_text: string;
  deadline_date?: string | null;
  close_date?: string | null;
  received_date?: string | null;
  source_check_id?: number | null;
  source_customer_id?: number | null;
  source_expert_id?: number | null;
  created_at: string;
  updated_at: string;
  section?: ProjectSection | null;
  employee?: Employee | null;
  status?: StatusDict | null;
}

export interface CommentRowOut {
  comment_id: number;
  comment_source: string;
  comment_text: string;
  full_name?: string | null;
  deadline_date?: string | null;
  status_name: string;
  close_date?: string | null;
  section_name?: string | null;
  received_date?: string | null;
}

export interface CommentPrintForm {
  project_id: number;
  project_name: string;
  customer_name: string;
  chief_engineer_name?: string | null;
  project_manager_name?: string | null;
  rows: CommentRowOut[];
}

export interface TransferCommentsResponse {
  transferred_internal: number;
  transferred_customer: number;
  transferred_expert: number;
  total: number;
}
