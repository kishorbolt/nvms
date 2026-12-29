import React, { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Bell,
  ExternalLink,
  Image as ImageIcon,
  LayoutDashboard,
  LogOut,
  Menu,
  PlusCircle,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { SchoolEmblem } from '../components/common/SchoolEmblem';
import { SCHOOL_INFO } from '../constants/schoolInfo';

const ADMIN_NAV = [
  { label: 'Dashboard', to: '/admin/dashboard', icon: LayoutDashboard },
  { label: 'All Notices', to: '/admin/notices', icon: Bell },
  { label: 'Create Notice', to: '/admin/notices/create', icon: PlusCircle },
  { label: 'Media Library', to: '/admin/media', icon: ImageIcon },
];

export const AdminLayout: React.FC = () => {
  const { admin, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/admin/login', { replace: true });
  };

  return (
    <div className="min-h-screen flex bg-ivory-50 text-slate-800">
      {/* Mobile Overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/25 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-white border-r border-slate-200 text-slate-700 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="px-5 py-4 border-b border-slate-200 bg-ivory-100/70 flex items-center justify-between">
          <Link to="/admin/dashboard" className="flex items-center gap-2.5 min-w-0">
            <div className="bg-white rounded-lg p-1 border border-amber-200/80 shadow-sm shrink-0">
              <SchoolEmblem className="h-8 w-8" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-bold text-navy-950 leading-tight truncate">
                {SCHOOL_INFO.shortName}
              </p>
              <p className="text-[11px] text-orange-600 font-semibold truncate">
                Notice Board CMS
              </p>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1 text-slate-500 hover:text-slate-900"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {ADMIN_NAV.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/admin/notices'}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-orange-50 text-orange-700 font-semibold border border-orange-200/80 shadow-2xs'
                      : 'text-slate-700 hover:bg-ivory-100 hover:text-navy-950'
                  }`
                }
              >
                <Icon className="h-4 w-4 text-orange-600" />
                {item.label}
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-200 bg-ivory-50/70 space-y-2">
          <Link
            to="/notices"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center justify-between px-3 py-2 rounded-lg text-xs font-semibold bg-white border border-amber-200 text-navy-900 hover:bg-orange-50 hover:border-orange-300 transition-colors"
          >
            View Public Notice Board
            <ExternalLink className="h-3.5 w-3.5 text-orange-600" />
          </Link>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-semibold text-rose-700 hover:bg-rose-50 transition-colors"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-4 sm:px-6 py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg border border-slate-200 text-slate-700 hover:bg-orange-50"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-sm sm:text-base font-semibold text-navy-950">
              Administrator CMS Workspace
            </h1>
          </div>

          <div className="flex items-center gap-3">
            <div className="text-right hidden sm:block">
              <p className="text-sm font-semibold text-slate-900">{admin?.full_name}</p>
              <p className="text-xs text-slate-500">
                @{admin?.username} • {admin?.role}
              </p>
            </div>
            <div className="h-9 w-9 rounded-full bg-orange-100 border border-orange-200 text-orange-800 flex items-center justify-center text-sm font-bold">
              {admin?.full_name?.charAt(0).toUpperCase() || 'A'}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
