import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Archive,
  Bell,
  CheckCircle2,
  Clock,
  FileEdit,
  Image as ImageIcon,
  Pin,
  PlusCircle,
  RefreshCw,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { StatusBadge } from '../../components/common/StatusBadge';
import { dashboardService } from '../../services/dashboardService';
import { DashboardSummary } from '../../types/api';
import { extractErrorMessage, formatDate } from '../../utils/format';

export const AdminDashboardPage: React.FC = () => {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSummary = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await dashboardService.getSummary(6);
      setSummary(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load dashboard statistics.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  if (loading) return <LoadingSpinner label="Loading dashboard statistics..." />;

  if (error || !summary) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-xl p-6 text-rose-800 text-sm space-y-3">
        <p className="font-semibold">{error || 'Dashboard data unavailable.'}</p>
        <button
          type="button"
          onClick={loadSummary}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-rose-700 text-white text-xs font-semibold hover:bg-rose-800"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Retry
        </button>
      </div>
    );
  }

  const statCards = [
    { label: 'Total Notices', value: summary.total_notices, icon: Bell, color: 'bg-navy-50 text-navy-800' },
    { label: 'Published', value: summary.published_notices, icon: CheckCircle2, color: 'bg-emerald-50 text-emerald-700' },
    { label: 'Drafts', value: summary.draft_notices, icon: FileEdit, color: 'bg-amber-50 text-amber-700' },
    { label: 'Archived', value: summary.archived_notices, icon: Archive, color: 'bg-slate-100 text-slate-700' },
    { label: 'Pinned', value: summary.pinned_notices, icon: Pin, color: 'bg-indigo-50 text-indigo-700' },
    { label: 'Expired', value: summary.expired_notices, icon: Clock, color: 'bg-rose-50 text-rose-700' },
    { label: 'Media Assets', value: summary.total_media_files, icon: ImageIcon, color: 'bg-teal-50 text-teal-700' },
  ];

  return (
    <div className="space-y-6">
      {/* Header + Quick Actions */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-serif text-2xl font-bold text-slate-900">Dashboard Overview</h2>
          <p className="text-sm text-slate-600">
            Live metrics from PostgreSQL for V Nalini Vidyalaya Digital Notice Board.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/admin/notices/create"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-orange-600 hover:bg-orange-700 text-white text-sm font-semibold shadow-sm transition-colors"
          >
            <PlusCircle className="h-4 w-4" />
            Create Notice
          </Link>
          <Link
            to="/admin/notices"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm font-semibold"
          >
            Manage Notices
          </Link>
        </div>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-7 gap-4">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className={`h-9 w-9 rounded-lg flex items-center justify-center mb-3 ${card.color}`}>
                <Icon className="h-4 w-4" />
              </div>
              <p className="text-2xl font-bold text-slate-900">{card.value}</p>
              <p className="text-xs font-medium text-slate-500 mt-0.5">{card.label}</p>
            </div>
          );
        })}
      </div>

      {/* Category Distribution Chart + Recent Notices */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="font-serif text-lg font-bold text-slate-900 mb-1">
            Notices by Category
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Total vs. published announcements across configured categories
          </p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={summary.category_breakdown}
                margin={{ top: 10, right: 16, left: -16, bottom: 20 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="category_name"
                  tick={{ fontSize: 11, fill: '#475569' }}
                  interval={0}
                  angle={-20}
                  textAnchor="end"
                  height={60}
                />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="total_count" name="Total" fill="#1e4b85" radius={[4, 4, 0, 0]} />
                <Bar dataKey="published_count" name="Published" fill="#059669" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-6 bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-serif text-lg font-bold text-slate-900">Recent Announcements</h3>
              <p className="text-xs text-slate-500">Latest created or updated notices</p>
            </div>
            <Link to="/admin/notices" className="text-xs font-semibold text-navy-700 hover:underline">
              View All
            </Link>
          </div>

          {summary.recent_notices.length === 0 ? (
            <p className="text-sm text-slate-500 py-8 text-center">No notices created yet.</p>
          ) : (
            <div className="divide-y divide-slate-100 flex-1">
              {summary.recent_notices.map((notice) => (
                <div key={notice.id} className="py-3 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <Link
                      to={`/admin/notices/edit/${notice.id}`}
                      className="text-sm font-semibold text-slate-900 hover:text-navy-700 truncate block"
                    >
                      {notice.title}
                    </Link>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {notice.category.name} • Updated {formatDate(notice.updated_at)}
                    </p>
                  </div>
                  <StatusBadge status={notice.status} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
