/**
 * Утилиты форматирования и преобразования значений для UI.
 */

/** ISO-дата (YYYY-MM-DD) -> DD.MM.YYYY. Возвращает пустую строку для null/undefined. */
export function formatDate(iso?: string | null): string {
  if (!iso) return '';
  // Берём первые 10 символов — даже если пришло "2025-02-01T00:00:00"
  const part = iso.slice(0, 10);
  const [y, m, d] = part.split('-');
  if (!y || !m || !d) return iso;
  return `${d}.${m}.${y}`;
}

/** ISO-datetime -> DD.MM.YYYY HH:mm */
export function formatDateTime(iso?: string | null): string {
  if (!iso) return '';
  const dt = new Date(iso);
  if (isNaN(dt.getTime())) return iso;
  const dd = String(dt.getDate()).padStart(2, '0');
  const mm = String(dt.getMonth() + 1).padStart(2, '0');
  const yyyy = dt.getFullYear();
  const hh = String(dt.getHours()).padStart(2, '0');
  const min = String(dt.getMinutes()).padStart(2, '0');
  return `${dd}.${mm}.${yyyy} ${hh}:${min}`;
}

/** Преобразовать значение в дату для <input type="date">. */
export function dateForInput(value?: string | null): string {
  if (!value) return '';
  return value.slice(0, 10);
}

/** Локализованное название статуса проекта. */
export function projectStatusLabel(status: string): string {
  const map: Record<string, string> = {
    draft: 'Черновик',
    in_progress: 'В работе',
    on_approval: 'На согласовании',
    completed: 'Завершён',
    suspended: 'Приостановлен',
  };
  return map[status] ?? status;
}

export const PROJECT_STATUS_OPTIONS = [
  { value: 'draft', label: 'Черновик' },
  { value: 'in_progress', label: 'В работе' },
  { value: 'on_approval', label: 'На согласовании' },
  { value: 'completed', label: 'Завершён' },
  { value: 'suspended', label: 'Приостановлен' },
];

/** Локализованное название источника замечания. */
export function commentSourceLabel(src: string): string {
  const map: Record<string, string> = {
    internal_check: 'Внутренняя проверка',
    customer: 'Заказчик',
    expert: 'Экспертиза',
  };
  return map[src] ?? src;
}

export const COMMENT_SOURCE_OPTIONS = [
  { value: 'internal_check', label: 'Внутренняя проверка' },
  { value: 'customer', label: 'Заказчик' },
  { value: 'expert', label: 'Экспертиза' },
];
