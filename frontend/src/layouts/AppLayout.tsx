/**
 * Основной layout приложения: боковое меню (sidebar) + шапка + рабочая область.
 * Строгий корпоративный стиль (требование брифа).
 */
import { NavLink, useNavigate, Outlet } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';

interface NavItem {
  to: string;
  label: string;
  roles: string[] | null;
}

const NAV_ITEMS: NavItem[] = [
  // Главная панель — доступна всем (счётчики)
  { to: '/', label: 'Главная панель', roles: null },

  // Работа с документами проекта — только ГИП и руководитель проекта
  { to: '/projects', label: 'Проекты', roles: ['gip_employee', 'project_lead'] },
  { to: '/technical-tasks', label: 'Технические задания', roles: ['gip_employee', 'project_lead'] },
  { to: '/schedules', label: 'Календарные планы', roles: ['gip_employee', 'project_lead'] },
  { to: '/decisions', label: 'Проектные решения', roles: ['gip_employee', 'project_lead'] },
  { to: '/comments', label: 'Замечания', roles: ['gip_employee', 'project_lead'] },

  // Управление справочниками, сотрудниками, пользователями — только администратор
  { to: '/employees', label: 'Сотрудники', roles: ['admin'] },
  { to: '/dictionaries', label: 'Справочники', roles: ['admin'] },
  { to: '/administration', label: 'Администрирование', roles: ['admin'] },
];

export default function AppLayout() {
  const { user, logout, hasRole } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="flex h-screen overflow-hidden">
      {/* ===== Sidebar ===== */}
      <aside className="w-64 bg-sidebar text-slate-200 flex flex-col flex-shrink-0">
        <div className="px-4 py-4 border-b border-slate-700">
          <div className="font-semibold text-white leading-tight">
            АСУ «ЭталонПроект»
          </div>
          <div className="text-xs text-slate-400 mt-0.5">
            Подсистема управления проектированием
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto py-2">
          {NAV_ITEMS.filter((item) => item.roles === null || hasRole(...item.roles)).map(
            (item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `block px-4 py-2 text-sm transition-colors ${
                    isActive
                      ? 'bg-accent text-white font-medium'
                      : 'text-slate-300 hover:bg-sidebarHover'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ),
          )}
        </nav>

        <div className="px-4 py-3 border-t border-slate-700 text-xs text-slate-400">
          v1.0.0 · ООО «ЭталонПроект»
        </div>
      </aside>

      {/* ===== Основная область ===== */}
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="bg-white border-b border-slate-200 px-6 py-3 flex items-center justify-between flex-shrink-0">
          <div className="text-sm text-slate-500">
            Отдел главных инженеров проекта
          </div>
          <div className="flex items-center gap-4">
            <div className="text-right">
              <div className="text-sm font-medium text-slate-800">
                {user?.full_name}
              </div>
              <div className="text-xs text-slate-500">{user?.role_name}</div>
            </div>
            <button onClick={handleLogout} className="btn-secondary py-1.5">
              Выход
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
