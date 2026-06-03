/**
 * UI-компоненты: модальное окно, бейдж статуса, пагинация, индикаторы.
 */
import React from 'react';

// ============ Modal ============

interface ModalProps {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  footer?: React.ReactNode;
  width?: string;
}

export function Modal({ open, title, onClose, children, footer, width = 'max-w-2xl' }: ModalProps) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/40 p-4 overflow-y-auto"
      onMouseDown={onClose}
    >
      <div
        className={`panel w-full ${width} mt-12`}
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="panel-header">
          <h3 className="font-semibold text-slate-800">{title}</h3>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700 text-xl leading-none">
            &times;
          </button>
        </div>
        <div className="panel-body">{children}</div>
        {footer && (
          <div className="px-4 py-3 border-t border-slate-200 flex justify-end gap-2">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}

// ============ StatusBadge ============

/** Цвет бейджа подбирается по коду/названию статуса. */
export function StatusBadge({ status }: { status?: string | null }) {
  if (!status) return <span className="text-slate-400">—</span>;

  const s = status.toLowerCase();
  let cls = 'bg-slate-100 text-statusNeutral';

  if (/(соглас|выполн|устран|заверш|approved|completed|resolved)/.test(s)) {
    cls = 'bg-green-100 text-statusOk';
  } else if (/(рассмотр|работе|выполня|доработ|progress|review|revision)/.test(s)) {
    cls = 'bg-amber-100 text-statusWarn';
  } else if (/(отклон|приостан|rejected|suspended)/.test(s)) {
    cls = 'bg-red-100 text-statusErr';
  }

  return <span className={`badge ${cls}`}>{status}</span>;
}

// ============ Pagination ============

interface PaginationProps {
  page: number;
  pageSize: number;
  total: number;
  onChange: (page: number) => void;
}

export function Pagination({ page, pageSize, total, onChange }: PaginationProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  if (totalPages <= 1) return null;

  return (
    <div className="flex items-center justify-between text-sm text-slate-600 mt-3">
      <span>
        Всего записей: {total} · страница {page} из {totalPages}
      </span>
      <div className="flex gap-1">
        <button
          className="btn-secondary px-2.5 py-1"
          disabled={page <= 1}
          onClick={() => onChange(page - 1)}
        >
          ← Назад
        </button>
        <button
          className="btn-secondary px-2.5 py-1"
          disabled={page >= totalPages}
          onClick={() => onChange(page + 1)}
        >
          Вперёд →
        </button>
      </div>
    </div>
  );
}

// ============ Spinner ============

export function Spinner({ label = 'Загрузка...' }: { label?: string }) {
  return (
    <div className="flex items-center justify-center py-12 text-slate-400 text-sm">
      <div className="animate-spin h-5 w-5 border-2 border-slate-300 border-t-accent rounded-full mr-2" />
      {label}
    </div>
  );
}

// ============ EmptyState ============

export function EmptyState({ message = 'Нет данных' }: { message?: string }) {
  return (
    <div className="text-center py-12 text-slate-400 text-sm">{message}</div>
  );
}

// ============ ErrorBanner ============

export function ErrorBanner({ message }: { message?: string | null }) {
  if (!message) return null;
  return (
    <div className="bg-red-50 border border-red-200 text-statusErr text-sm rounded px-3 py-2 mb-3">
      {message}
    </div>
  );
}

// ============ PageHeader ============

interface PageHeaderProps {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}

export function PageHeader({ title, subtitle, actions }: PageHeaderProps) {
  return (
    <div className="flex items-start justify-between mb-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-800">{title}</h1>
        {subtitle && <p className="text-sm text-slate-500 mt-0.5">{subtitle}</p>}
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </div>
  );
}
