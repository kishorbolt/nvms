import React from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { PaginationMeta } from '../../types/api';

interface PaginationControlsProps {
  meta: PaginationMeta;
  onPageChange: (page: number) => void;
}

export const PaginationControls: React.FC<PaginationControlsProps> = ({ meta, onPageChange }) => {
  if (meta.total_pages <= 1) return null;

  return (
    <div className="flex flex-wrap items-center justify-between gap-4 pt-4 border-t border-slate-200">
      <p className="text-sm text-slate-600">
        Page <span className="font-semibold text-slate-900">{meta.page}</span> of{' '}
        <span className="font-semibold text-slate-900">{meta.total_pages}</span> ({meta.total_items}{' '}
        items)
      </p>
      <div className="flex items-center gap-2">
        <button
          type="button"
          disabled={!meta.has_prev}
          onClick={() => onPageChange(meta.page - 1)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          <ChevronLeft className="h-4 w-4" />
          Previous
        </button>
        <button
          type="button"
          disabled={!meta.has_next}
          onClick={() => onPageChange(meta.page + 1)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          Next
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
};
