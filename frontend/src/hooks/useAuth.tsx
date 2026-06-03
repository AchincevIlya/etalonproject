/**
 * Контекст аутентификации.
 * Хранит текущего пользователя, токен (в sessionStorage), методы login/logout.
 */
import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { authApi } from '../api';
import { getStoredToken, setStoredToken } from '../api/client';
import type { UserMe } from '../types';

interface AuthContextValue {
  user: UserMe | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  /** Проверка наличия одной из ролей. admin проходит всегда. */
  hasRole: (...roles: string[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserMe | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return;
    }
    authApi
      .me()
      .then((me) => setUser(me))
      .catch(() => {
        setStoredToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = useCallback(async (username: string, password: string) => {
    const resp = await authApi.login(username, password);
    setStoredToken(resp.access_token);
    const me = await authApi.me();
    setUser(me);
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // даже если запрос упал — чистим локально
    }
    setStoredToken(null);
    setUser(null);
  }, []);

  const hasRole = useCallback(
    (...roles: string[]) => {
      if (!user) return false;
      // Админ НЕ имеет автодоступа ко всем ролям.
      // Согласно новому разграничению прав, администратор работает только
      // со справочниками, сотрудниками и пользователями системы; документы
      // проектов и операции над ними ему недоступны.
      return roles.includes(user.role_code);
    },
    [user],
  );

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, hasRole }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth должен использоваться внутри AuthProvider');
  }
  return ctx;
}
