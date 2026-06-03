/**
 * Корневой компонент с маршрутизацией.
 * Защищённые маршруты требуют авторизации; часть — определённых ролей.
 */
import React from 'react';
import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { useAuth } from './hooks/useAuth';
import { Spinner } from './components/UI';

import AppLayout from './layouts/AppLayout';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import ProjectsPage from './pages/ProjectsPage';
import TechnicalTasksPage from './pages/TechnicalTasksPage';
import SchedulesPage from './pages/SchedulesPage';
import DecisionsPage from './pages/DecisionsPage';
import CommentsPage from './pages/CommentsPage';
import EmployeesPage from './pages/EmployeesPage';
import DictionariesPage from './pages/DictionariesPage';
import AdministrationPage from './pages/AdministrationPage';

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="h-screen flex items-center justify-center">
        <Spinner label="Проверка авторизации..." />
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }
  return <>{children}</>;
}

function RequireRole({ roles, children }: { roles: string[]; children: React.ReactNode }) {
  const { hasRole } = useAuth();
  if (!hasRole(...roles)) {
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route
        element={
          <RequireAuth>
            <AppLayout />
          </RequireAuth>
        }
      >
        <Route path="/" element={<DashboardPage />} />
        <Route
          path="/projects"
          element={
            <RequireRole roles={['gip_employee', 'project_lead']}>
              <ProjectsPage />
            </RequireRole>
          }
        />
        <Route
          path="/technical-tasks"
          element={
            <RequireRole roles={['gip_employee', 'project_lead']}>
              <TechnicalTasksPage />
            </RequireRole>
          }
        />
        <Route
          path="/schedules"
          element={
            <RequireRole roles={['gip_employee', 'project_lead']}>
              <SchedulesPage />
            </RequireRole>
          }
        />
        <Route
          path="/decisions"
          element={
            <RequireRole roles={['gip_employee', 'project_lead']}>
              <DecisionsPage />
            </RequireRole>
          }
        />
        <Route
          path="/comments"
          element={
            <RequireRole roles={['gip_employee', 'project_lead']}>
              <CommentsPage />
            </RequireRole>
          }
        />
        <Route
          path="/employees"
          element={
            <RequireRole roles={['admin']}>
              <EmployeesPage />
            </RequireRole>
          }
        />
        <Route
          path="/dictionaries"
          element={
            <RequireRole roles={['admin']}>
              <DictionariesPage />
            </RequireRole>
          }
        />
        <Route
          path="/administration"
          element={
            <RequireRole roles={['admin']}>
              <AdministrationPage />
            </RequireRole>
          }
        />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
