import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Archive,
  CheckCircle2,
  Edit3,
  Eye,
  Pin,
  PlusCircle,
  RefreshCw,
  Search,
  Trash2,
} from 'lucide-react';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationControls } from '../../components/common/PaginationControls';
import { StatusBadge } from '../../components/common/StatusBadge';
import { NoticeDetailModal } from '../../components/public/NoticeDetailModal';
import { noticeService } from '../../services/noticeService';
import { NoticeAdmin, NoticeCategory, NoticeStatus, PaginationMeta } from '../../types/api';
import { extractErrorMessage, formatDate } from '../../utils/format';

export const AdminNoticesPage: React.FC = () => {
  const [notices, setNotices] = useState<NoticeAdmin[]>([]);
  const [categories, setCategories] = useState<NoticeCategory[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 15,
    total_items: 0,
    total_pages: 0,
    has_next: false,
    has_prev: false,
  });

  const [statusFilter, setStatusFilter] = useState<NoticeStatus | ''>('');
  const [categoryFilter, setCategoryFilter] = useState<string>('');
  const [searchInput, setSearchInput] = useState<string>('');
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [page, setPage] = useState<number>(1);

  const [loading, setLoading] = useState<boolean>(true);
  const [actionId, setActionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [previewNotice, setPreviewNotice] = useState<NoticeAdmin | null>(null);

  useEffect(() => {
    noticeService.getAdminCategories().then(setCategories).catch(() => {});
  }, []);

  const loadNotices = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await noticeService.getAdminNotices({
        page,
        page_size: 15,
        status: statusFilter,
        category_id: categoryFilter || undefined,
        search: searchTerm || undefined,
      });
      setNotices(data.items);
      setMeta(data.meta);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch notices.'));
    } finally {
      setLoading(false);
    }
  }, [page, statusFilter, categoryFilter, searchTerm]);

  useEffect(() => {
    loadNotices();
  }, [loadNotices]);

  const handlePublish = async (id: string) => {
    setActionId(id);
    setError(null);
    setFeedback(null);
    try {
      await noticeService.publishNotice(id);
      setFeedback('Notice published and is now visible on the public Notice Board.');
      await loadNotices();
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to publish notice.'));
    } finally {
      setActionId(null);
    }
  };

  const handleArchive = async (id: string) => {
    setActionId(id);
    setError(null);
    setFeedback(null);
    try {
      await noticeService.archiveNotice(id);
      setFeedback('Notice archived and removed from public view.');
      await loadNotices();
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to archive notice.'));
    } finally {
      setActionId(null);
    }
  };

  const handleDelete = async (notice: NoticeAdmin) => {
    if (!window.confirm(`Permanently delete "${notice.title}"?`)) return;
    setActionId(notice.id);
    setError(null);
    setFeedback(null);
    try {
      await noticeService.deleteNotice(notice.id);
      setFeedback('Notice deleted permanently.');
      await loadNotices();
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to delete notice.'));
    } finally {
      setActionId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-serif text-2xl font-bold text-slate-900">Notice Management</h2>
          <p className="text-sm text-slate-600">
            Create, edit, publish, archive, and manage school circulars.
          </p>
        </div>
        <Link
          to="/admin/notices/create"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-orange-600 hover:bg-orange-700 text-white text-sm font-semibold shadow-sm transition-colors"
        >
          <PlusCircle className="h-4 w-4" />
          Create Notice
        </Link>
      </div>

      {feedback && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-3 text-sm text-emerald-800">
          {feedback}
        </div>
      )}
      {error && (
        <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-800 flex flex-wrap items-center justify-between gap-3">
          <span>{error}</span>
          <button
            type="button"
            onClick={loadNotices}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-700 text-white text-xs font-semibold hover:bg-rose-800"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      )}

      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-col lg:flex-row gap-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setPage(1);
            setSearchTerm(searchInput.trim());
          }}
          className="flex-1 flex gap-2"
        >
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search title or description..."
              className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-orange-600 hover:bg-orange-700 text-white text-sm font-semibold transition-colors"
          >
            Search
          </button>
        </form>

        <select
          value={statusFilter}
          onChange={(e) => {
            setPage(1);
            setStatusFilter(e.target.value as NoticeStatus | '');
          }}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
          aria-label="Filter by status"
        >
          <option value="">All Statuses</option>
          <option value="PUBLISHED">Published</option>
          <option value="DRAFT">Draft</option>
          <option value="EXPIRED">Expired</option>
          <option value="ARCHIVED">Archived</option>
        </select>

        <select
          value={categoryFilter}
          onChange={(e) => {
            setPage(1);
            setCategoryFilter(e.target.value);
          }}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
          aria-label="Filter by category"
        >
          <option value="">All Categories</option>
          {categories.map((cat) => (
            <option key={cat.id} value={cat.id}>
              {cat.name}
            </option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <LoadingSpinner label="Loading notices..." />
        ) : notices.length === 0 ? (
          <div className="p-10 text-center text-slate-500 text-sm">
            No notices match the selected filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-600">
                <tr>
                  <th className="px-4 py-3 text-left">Notice Title</th>
                  <th className="px-4 py-3 text-left">Category</th>
                  <th className="px-4 py-3 text-left">Publication Date</th>
                  <th className="px-4 py-3 text-left">Status</th>
                  <th className="px-4 py-3 text-left">Pinned</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {notices.map((notice) => {
                  const busy = actionId === notice.id;
                  return (
                    <tr key={notice.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3.5 max-w-xs">
                        <p className="font-semibold text-slate-900 truncate">{notice.title}</p>
                        <p className="text-xs text-slate-500">
                          {notice.featured_image ? 'Image • ' : ''}
                          {notice.pdf_attachment ? 'PDF • ' : ''}
                          {notice.video_url ? 'Video' : ''}
                        </p>
                      </td>
                      <td className="px-4 py-3.5 text-slate-700 whitespace-nowrap">
                        {notice.category.name}
                      </td>
                      <td className="px-4 py-3.5 text-slate-600 whitespace-nowrap">
                        {formatDate(notice.published_at || notice.created_at)}
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        <StatusBadge status={notice.status} />
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        {notice.is_pinned ? (
                          <span className="inline-flex items-center gap-1 text-xs font-semibold text-amber-700">
                            <Pin className="h-3.5 w-3.5" /> Pinned
                          </span>
                        ) : (
                          <span className="text-xs text-slate-400">No</span>
                        )}
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => setPreviewNotice(notice)}
                            title="Preview Notice"
                            className="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-100"
                          >
                            <Eye className="h-4 w-4" />
                          </button>
                          <Link
                            to={`/admin/notices/edit/${notice.id}`}
                            title="Edit Notice"
                            className="p-1.5 rounded-lg border border-slate-200 text-navy-700 hover:bg-navy-50"
                          >
                            <Edit3 className="h-4 w-4" />
                          </Link>
                          {notice.status !== 'PUBLISHED' && (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => handlePublish(notice.id)}
                              title="Publish Notice"
                              className="p-1.5 rounded-lg border border-emerald-200 text-emerald-700 hover:bg-emerald-50 disabled:opacity-50"
                            >
                              <CheckCircle2 className="h-4 w-4" />
                            </button>
                          )}
                          {notice.status !== 'ARCHIVED' && (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => handleArchive(notice.id)}
                              title="Archive Notice"
                              className="p-1.5 rounded-lg border border-amber-200 text-amber-700 hover:bg-amber-50 disabled:opacity-50"
                            >
                              <Archive className="h-4 w-4" />
                            </button>
                          )}
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => handleDelete(notice)}
                            title="Delete Notice"
                            className="p-1.5 rounded-lg border border-rose-200 text-rose-700 hover:bg-rose-50 disabled:opacity-50"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        <div className="px-4 pb-4">
          <PaginationControls meta={meta} onPageChange={setPage} />
        </div>
      </div>

      <NoticeDetailModal notice={previewNotice} onClose={() => setPreviewNotice(null)} />
    </div>
  );
};
