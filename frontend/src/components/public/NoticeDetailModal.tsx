import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Calendar,
  Clock,
  Download,
  ExternalLink,
  FileText,
  Pin,
  Video,
  X,
} from 'lucide-react';
import { NoticePublic } from '../../types/api';
import {
  formatDate,
  formatFileSize,
  getYouTubeEmbedUrl,
  resolveMediaUrl,
} from '../../utils/format';

interface NoticeDetailModalProps {
  notice: NoticePublic | null;
  onClose: () => void;
}

export const NoticeDetailModal: React.FC<NoticeDetailModalProps> = ({ notice, onClose }) => {
  const [imageError, setImageError] = useState(false);

  useEffect(() => {
    setImageError(false);
  }, [notice?.id]);

  useEffect(() => {
    if (!notice) return;
    const handleKey = (evt: KeyboardEvent) => {
      if (evt.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [notice, onClose]);

  if (!notice) return null;

  const imageUrl = resolveMediaUrl(notice.featured_image?.public_url);
  const pdfUrl = resolveMediaUrl(notice.pdf_attachment?.public_url);
  const embedUrl = getYouTubeEmbedUrl(notice.video_url);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-xs p-4 overflow-y-auto"
      role="dialog"
      aria-modal="true"
      aria-labelledby="notice-detail-title"
      onClick={onClose}
    >
      <div
        className="relative w-full max-w-3xl bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden my-8 max-h-[90vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4 px-6 py-5 border-b border-slate-200 bg-ivory-100/70">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-semibold bg-orange-50 text-orange-700 border border-orange-200">
                {notice.category.name}
              </span>
              {notice.is_pinned && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-md text-xs font-semibold bg-amber-100 text-amber-800">
                  <Pin className="h-3 w-3" />
                  Pinned Announcement
                </span>
              )}
            </div>
            <h2 id="notice-detail-title" className="font-serif text-xl sm:text-2xl font-bold text-navy-950">
              {notice.title}
            </h2>
            <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <Calendar className="h-3.5 w-3.5 text-orange-500" />
                Published: {formatDate(notice.published_at || notice.created_at)}
              </span>
              {notice.expires_at && (
                <span className="inline-flex items-center gap-1.5">
                  <Clock className="h-3.5 w-3.5 text-orange-500" />
                  Valid Until: {formatDate(notice.expires_at)}
                </span>
              )}
              <Link
                to={`/notices/${notice.id}`}
                onClick={onClose}
                className="inline-flex items-center gap-1 text-orange-700 font-semibold hover:underline"
              >
                <ExternalLink className="h-3.5 w-3.5" />
                Open Full Page
              </Link>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-lg text-slate-500 hover:text-slate-900 hover:bg-orange-50 transition-colors"
            aria-label="Close notice details"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Scrollable Content */}
        <div className="p-6 overflow-y-auto space-y-6">
          {imageUrl && !imageError && (
            <div className="rounded-xl overflow-hidden border border-slate-200 bg-slate-100">
              <img
                src={imageUrl}
                alt={notice.title}
                onError={() => setImageError(true)}
                className="w-full max-h-96 object-contain mx-auto"
              />
            </div>
          )}

          <div className="prose prose-slate max-w-none">
            <p className="text-slate-700 leading-relaxed whitespace-pre-line text-[15px]">
              {notice.description}
            </p>
          </div>

          {notice.pdf_attachment && pdfUrl && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 rounded-lg bg-rose-100 text-rose-700 flex items-center justify-center">
                    <FileText className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-slate-900">
                      {notice.pdf_attachment.original_filename}
                    </p>
                    <p className="text-xs text-slate-500">
                      PDF Circular • {formatFileSize(notice.pdf_attachment.file_size)}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <a
                    href={pdfUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    Open PDF
                  </a>
                  <a
                    href={pdfUrl}
                    download={notice.pdf_attachment.original_filename}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-orange-600 text-white hover:bg-orange-700 transition-colors"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Download PDF
                  </a>
                </div>
              </div>

              <div className="rounded-lg overflow-hidden border border-slate-200 bg-white">
                <iframe
                  src={pdfUrl}
                  title={notice.pdf_attachment.original_filename}
                  className="w-full h-80"
                />
              </div>
            </div>
          )}

          {notice.video_url && (
            <div className="rounded-xl border border-slate-200 bg-ivory-50 p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-2 text-sm font-semibold text-slate-900">
                  <Video className="h-4 w-4 text-orange-600" />
                  Video Announcement
                </span>
                <a
                  href={notice.video_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-orange-700 hover:underline"
                >
                  Watch Externally
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
              {embedUrl && (
                <div className="aspect-video w-full rounded-lg overflow-hidden bg-slate-100 border border-slate-200">
                  <iframe
                    src={embedUrl}
                    title={`Video for ${notice.title}`}
                    className="w-full h-full"
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                    allowFullScreen
                  />
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
