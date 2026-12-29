import React, { useState } from 'react';
import { Calendar, FileText, Pin, PlayCircle, ArrowRight } from 'lucide-react';
import { NoticePublic } from '../../types/api';
import { formatDate, resolveMediaUrl } from '../../utils/format';

interface NoticeCardProps {
  notice: NoticePublic;
  onSelect: (notice: NoticePublic) => void;
}

export const NoticeCard: React.FC<NoticeCardProps> = ({ notice, onSelect }) => {
  const [imageError, setImageError] = useState(false);
  const imageUrl = resolveMediaUrl(notice.featured_image?.public_url);

  return (
    <article
      className="group bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md hover:border-navy-200 transition-all duration-200 flex flex-col"
    >
      {imageUrl && !imageError && (
        <div className="aspect-[16/9] w-full bg-slate-100 overflow-hidden border-b border-slate-100">
          <img
            src={imageUrl}
            alt={notice.title}
            onError={() => setImageError(true)}
            className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-300"
            loading="lazy"
          />
        </div>
      )}

      <div className="p-5 flex-1 flex flex-col">
        <div className="flex flex-wrap items-center gap-2 mb-3">
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-semibold bg-orange-50 text-orange-700 border border-orange-200">
            {notice.category.name}
          </span>
          {notice.is_pinned && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
              <Pin className="h-3 w-3" />
              Pinned
            </span>
          )}
        </div>

        <h3 className="font-serif text-lg font-bold text-navy-950 group-hover:text-orange-700 transition-colors line-clamp-2 mb-2">
          {notice.title}
        </h3>

        <p className="text-sm text-slate-600 line-clamp-3 mb-4 flex-1 whitespace-pre-line">
          {notice.description}
        </p>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-slate-100 text-xs text-slate-500">
          <span className="inline-flex items-center gap-1.5">
            <Calendar className="h-3.5 w-3.5 text-orange-500" />
            {formatDate(notice.published_at || notice.created_at)}
          </span>

          <div className="flex items-center gap-2">
            {notice.pdf_attachment && (
              <span className="inline-flex items-center gap-1 text-rose-700 font-medium">
                <FileText className="h-3.5 w-3.5" />
                PDF
              </span>
            )}
            {notice.video_url && (
              <span className="inline-flex items-center gap-1 text-orange-700 font-medium">
                <PlayCircle className="h-3.5 w-3.5" />
                Video
              </span>
            )}
          </div>
        </div>

        <button
          type="button"
          onClick={() => onSelect(notice)}
          className="mt-4 w-full inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg text-sm font-semibold text-orange-700 bg-orange-50 hover:bg-orange-600 hover:text-white border border-orange-200/80 transition-colors"
        >
          View Full Notice
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </article>
  );
};
