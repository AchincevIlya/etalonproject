/**
 * Страница авторизации.
 */
import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { Button, Input } from '../components/Form';
import { ErrorBanner } from '../components/UI';
import { extractError } from '../api/client';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const from = (location.state as { from?: string } | null)?.from ?? '/';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await login(username, password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-canvas p-4">
      <div className="panel w-full max-w-sm">
        <div className="px-6 py-5 border-b border-slate-200 text-center">
          <div className="font-semibold text-lg text-slate-800">
            АСУ «ЭталонПроект»
          </div>
          <div className="text-sm text-slate-500 mt-1">
            Подсистема управления проектированием
          </div>
        </div>

        <form onSubmit={handleSubmit} className="p-6">
          <ErrorBanner message={error} />

          <Input
            label="Имя пользователя"
            name="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoFocus
            required
            autoComplete="username"
          />
          <Input
            label="Пароль"
            name="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            autoComplete="current-password"
          />

          <Button
            type="submit"
            variant="primary"
            className="w-full mt-2"
            disabled={loading}
          >
            {loading ? 'Вход...' : 'Войти'}
          </Button>
        </form>

        <div className="px-6 py-3 border-t border-slate-200 bg-slate-50 text-xs text-slate-500">
          <div className="font-medium mb-1">Тестовые учётные записи:</div>
          <div>admin / admin123 — Администратор</div>
          <div>gip / gip123 — Сотрудник отдела ГИП</div>
          <div>lead / lead123 — Руководитель проекта</div>
        </div>
      </div>
    </div>
  );
}
