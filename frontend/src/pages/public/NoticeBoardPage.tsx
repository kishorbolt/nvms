import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Bell, Pin, RefreshCw, Search, XCircle } from 'lucide-react';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationControls } from '../../components/common/PaginationControls';
import { NoticeCard } from '../../components/public/NoticeCard';
import { NoticeDetailModal } from '../../components/public/NoticeDetailModal';
import { SCHOOL_INFO } from '../../constants/schoolInfo';
import { noticeService } from '../../services/noticeService';
import { NoticeCategory, NoticePublic, PaginationMeta } from '../../types/api';
import { extractErrorMessage } from '../../utils/format';

export const NoticeBoardPage: React.FC = () => {
  const [notices, setNotices] = useState<NoticePublic[]>([]);
  const [categories, setCategories] = useState<NoticeCategory[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 9,
    total_items: 0,
    total_pages: 0,
    has_next: false,
    has_prev: false,
  });

  const [selectedCategory, setSelectedCategory] = useState<string>('');
  const [searchInput, setSearchInput] = useState<string>('');
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [pinnedOnly, setPinnedOnly] = useState<boolean>(false);
  const [page, setPage] = useState<number>(1);

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [activeNotice, setActiveNotice] = useState<NoticePublic | null>(null);
  const requestSeqRef = useRef(0);

  const fetchCategories = useCallback(async () => {
    try {
      const data = await noticeService.getPublicCategories();
      setCategories(data);
    } catch (err) {
      if (import.meta.env.DEV) {
        console.warn('[NoticeBoard] Failed to load notice categories:', err);
      }
    }
  }, []);

  useEffect(() => {
    fetchCategories();
  }, [fetchCategories]);

  const fetchNotices = useCallback(async () => {
    const requestId = ++requestSeqRef.current;
    setLoading(true);
    setError(null);
    try {
      const response = await noticeService.getPublicNotices({
        page,
        page_size: 9,
        category_slug: selectedCategory || undefined,
        search: searchTerm || undefined,
        pinned_only: pinnedOnly,
      });
      if (requestId !== requestSeqRef.current) return;
      if (!Array.isArray(response?.items) || !response?.meta) {
        throw new Error('Received an unexpected notice response format from the server.');
      }
      setNotices(response.items);
      setMeta(response.meta);
    } catch (err) {
      if (requestId !== requestSeqRef.current) return;
      const message = extractErrorMessage(err, 'Unable to load notices from the server.');
      if (import.meta.env.DEV) {
        console.error('[NoticeBoard] Failed to fetch notices:', message);
      }
      setError(message);
    } finally {
      if (requestId === requestSeqRef.current) {
        setLoading(false);
      }
    }
  }, [page, selectedCategory, searchTerm, pinnedOnly]);

  useEffect(() => {
    fetchNotices();
  }, [fetchNotices]);

  const handleRetry = () => {
    if (categories.length === 0) {
      fetchCategories();
    }
    fetchNotices();
  };

  const hasActiveFilters = Boolean(selectedCategory || searchTerm || pinnedOnly);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    setSearchTerm(searchInput.trim());
  };

  const handleResetFilters = () => {
    setSelectedCategory('');
    setSearchInput('');
    setSearchTerm('');
    setPinnedOnly(false);
    setPage(1);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      {/* Page Banner */}
      <div className="bg-gradient-to-br from-ivory-100 via-white to-orange-50/60 text-slate-800 rounded-2xl p-7 sm:p-10 shadow-sm border border-amber-200/80 flex flex-wrap items-center justify-between gap-6">
        <div className="space-y-3 max-w-2xl">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-orange-50 text-orange-700 border border-orange-200">
            <Bell className="h-3.5 w-3.5 text-orange-600" />
            Official School Circulars &amp; Announcements
          </span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold tracking-tight text-navy-950">
            Digital Notice Board
          </h1>
          <p className="text-sm sm:text-base text-slate-600 leading-relaxed">
            View active announcements, examination schedules, holidays, and downloadable PDF
            circulars published by {SCHOOL_INFO.shortName} administration.
          </p>
        </div>

        {!loading && !error && (
          <div className="bg-white border border-amber-200 rounded-xl px-5 py-4 text-left sm:text-right shrink-0 shadow-sm">
            <p className="text-[11px] font-bold uppercase tracking-wider text-orange-600">
              Published Circulars
            </p>
            <p className="font-serif text-2xl sm:text-3xl font-bold text-navy-950 mt-0.5">
              {meta.total_items}
            </p>
          </div>
        )}
      </div>

      {/* Filter & Search Bar */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex flex-col md:flex-row gap-3">
          <form onSubmit={handleSearchSubmit} className="flex-1 flex gap-2">
            <div className="relative flex-1">
              <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search notices by title or keyword..."
                className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 text-sm text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-orange-500 focus:border-orange-500"
              />
            </div>
            <button
              type="submit"
              className="px-5 py-2.5 rounded-xl bg-orange-600 hover:bg-orange-700 text-white text-sm font-semibold transition-colors shadow-sm"
            >
              Search
            </button>
          </form>

          <button
            type="button"
            onClick={() => {
              setPage(1);
              setPinnedOnly((prev) => !prev);
            }}
            className={`inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold border transition-colors ${
              pinnedOnly
                ? 'bg-amber-50 border-amber-400 text-amber-900 shadow-sm'
                : 'bg-white border-slate-300 text-slate-700 hover:bg-orange-50/60 hover:border-orange-200'
            }`}
          >
            <Pin className={`h-4 w-4 ${pinnedOnly ? 'text-orange-600' : 'text-slate-500'}`} />
            Pinned Only
          </button>
        </div>

        {/* Category Chips */}
        <div className="flex flex-wrap items-center gap-2 pt-1">
          <button
            type="button"
            onClick={() => {
              setPage(1);
              setSelectedCategory('');
            }}
            className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition-colors ${
              selectedCategory === ''
                ? 'bg-orange-600 text-white shadow-sm'
                : 'bg-ivory-100 text-slate-700 hover:bg-orange-50 hover:text-orange-700'
            }`}
          >
            All Categories
          </button>
          {categories.map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => {
                setPage(1);
                setSelectedCategory(cat.slug);
              }}
              className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition-colors ${
                selectedCategory === cat.slug
                  ? 'bg-orange-600 text-white shadow-sm'
                  : 'bg-ivory-100 text-slate-700 hover:bg-orange-50 hover:text-orange-700'
              }`}
            >
              {cat.name}
              {typeof cat.published_notice_count === 'number' && ` (${cat.published_notice_count})`}
            </button>
          ))}
        </div>
      </div>

      {/* Results */}
      {loading ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm">
          <LoadingSpinner label="Loading notices from database..." />
        </div>
      ) : error ? (
        <div className="bg-rose-50 border border-rose-200 rounded-2xl p-8 text-center space-y-3">
          <XCircle className="h-8 w-8 text-rose-600 mx-auto" />
          <p className="text-sm font-semibold text-rose-900">{error}</p>
          <button
            type="button"
            onClick={handleRetry}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-rose-700 text-white text-xs font-semibold hover:bg-rose-800 disabled:opacity-50 transition-colors"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      ) : notices.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center space-y-3 shadow-sm">
          <p className="font-serif text-xl font-bold text-navy-950">
            {hasActiveFilters ? 'No Matching Notices Found' : 'No Published Notices Yet'}
          </p>
          <p className="text-sm text-slate-600 max-w-md mx-auto">
            {hasActiveFilters
              ? 'Try clearing your search keyword or selecting a different notice category.'
              : 'There are currently no active notices published by the school administration.'}
          </p>
          {hasActiveFilters && (
            <button
              type="button"
              onClick={handleResetFilters}
              className="px-4 py-2 rounded-xl bg-orange-600 text-white text-xs font-semibold hover:bg-orange-700 transition-colors"
            >
              Reset All Filters
            </button>
          )}
        </div>
      ) : (
        <>
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600 px-1">
            <span>
              Showing <strong className="text-navy-950">{notices.length}</strong> of{' '}
              <strong className="text-navy-950">{meta.total_items}</strong> active notice
              {meta.total_items === 1 ? '' : 's'}
            </span>
            {hasActiveFilters && (
              <button
                type="button"
                onClick={handleResetFilters}
                className="font-semibold text-navy-800 hover:text-amber-700 hover:underline transition-colors"
              >
                Clear active filters
              </button>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {notices.map((notice) => (
              <NoticeCard key={notice.id} notice={notice} onSelect={setActiveNotice} />
            ))}
          </div>

          <PaginationControls meta={meta} onPageChange={setPage} />
        </>
      )}

      <NoticeDetailModal notice={activeNotice} onClose={() => setActiveNotice(null)} />
    </div>
  );
};
