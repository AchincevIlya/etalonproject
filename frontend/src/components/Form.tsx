/**
 * Базовые UI-компоненты форм (строгий корпоративный стиль).
 */
import React from 'react';

// ============ Button ============

type ButtonVariant = 'primary' | 'secondary' | 'danger' | 'ghost';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
}

export function Button({ variant = 'secondary', className = '', children, ...rest }: ButtonProps) {
  const cls = {
    primary: 'btn-primary',
    secondary: 'btn-secondary',
    danger: 'btn-danger',
    ghost: 'btn-ghost',
  }[variant];
  return (
    <button className={`${cls} ${className}`} {...rest}>
      {children}
    </button>
  );
}

// ============ Input ============

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export function Input({ label, error, className = '', id, ...rest }: InputProps) {
  const inputId = id ?? rest.name;
  return (
    <div className="form-group">
      {label && (
        <label htmlFor={inputId} className="form-label">
          {label}
        </label>
      )}
      <input id={inputId} className={`form-input ${className}`} {...rest} />
      {error && <p className="text-xs text-statusErr mt-1">{error}</p>}
    </div>
  );
}

// ============ Select ============

interface SelectOption {
  value: string | number;
  label: string;
}

interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  error?: string;
  options: SelectOption[];
  placeholder?: string;
}

export function Select({
  label, error, options, placeholder, className = '', id, ...rest
}: SelectProps) {
  const selectId = id ?? rest.name;
  return (
    <div className="form-group">
      {label && (
        <label htmlFor={selectId} className="form-label">
          {label}
        </label>
      )}
      <select id={selectId} className={`form-select ${className}`} {...rest}>
        {placeholder && <option value="">{placeholder}</option>}
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      {error && <p className="text-xs text-statusErr mt-1">{error}</p>}
    </div>
  );
}

// ============ Textarea ============

interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
}

export function Textarea({ label, error, className = '', id, ...rest }: TextareaProps) {
  const taId = id ?? rest.name;
  return (
    <div className="form-group">
      {label && (
        <label htmlFor={taId} className="form-label">
          {label}
        </label>
      )}
      <textarea id={taId} className={`form-textarea ${className}`} rows={3} {...rest} />
      {error && <p className="text-xs text-statusErr mt-1">{error}</p>}
    </div>
  );
}
