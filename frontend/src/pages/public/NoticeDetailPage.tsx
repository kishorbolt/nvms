import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Calendar,
  Clock,
  Download,
  ExternalLink,
  FileText,
  Pin,
  RefreshCw,
  Video,
  XCircle,
} from 'lucide-react';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { noticeService } from '../../services/noticeService';
import { NoticePublic } from '../../types/api';
import {
  extractErrorMessage,
  formatDate,
  formatFileSize,
  getYouTubeEmbedUrl,
  resolveMediaUrl,
} from '../../utils/format';

export const NoticeDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [notice, setNotice] = useState<NoticePublic | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [imageError, setImageError] = useState<boolean>(false);

  const loadNotice = useCallback(async () => {
    if (!id) {
      setError('Notice identifier is missing.');
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await noticeService.getPublicNoticeById(id);
      setNotice(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load notice details.'));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadNotice();
  }, [loadNotice]);

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <LoadingSpinner label="Loading notice details..." />
      </div>
    );
  }

  if (error || !notice) {
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-6">
        <Link
          to="/notices"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-navy-800 hover:underline"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Digital Notice Board
        </Link>
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-8 text-center space-y-3">
          <XCircle className="h-8 w-8 text-rose-600 mx-auto" />
          <p className="text-sm font-semibold text-rose-900">
            {error || 'This notice could not be found or is no longer active.'}
          </p>
          <button
            type="button"
            onClick={loadNotice}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-rose-700 text-white text-xs font-semibold hover:bg-rose-800"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      </div>
    );
  }

  const imageUrl = resolveMediaUrl(notice.featured_image?.public_url);
  const pdfUrl = resolveMediaUrl(notice.pdf_attachment?.public_url);
  const embedUrl = getYouTubeEmbedUrl(notice.video_url);

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-6">
      <Link
        to="/notices"
        className="inline-flex items-center gap-1.5 text-sm font-semibold text-navy-800 hover:underline"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Digital Notice Board
      </Link>

      <article className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-6 sm:px-8 border-b border-slate-200 bg-ivory-100/70 space-y-3">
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

          <h1 className="font-serif text-2xl sm:text-3xl font-bold text-navy-950">
            {notice.title}
          </h1>

          <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500">
            <span className="inline-flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5" />
              Published: {formatDate(notice.published_at || notice.created_at)}
            </span>
            {notice.expires_at && (
              <span className="inline-flex items-center gap-1.5">
                <Clock className="h-3.5 w-3.5" />
                Valid Until: {formatDate(notice.expires_at)}
              </span>
            )}
          </div>
        </div>

        <div className="p-6 sm:p-8 space-y-6">
          {imageUrl && !imageError && (
            <div className="rounded-xl overflow-hidden border border-slate-200 bg-slate-100">
              <img
                src={imageUrl}
                alt={notice.title}
                onError={() => setImageError(true)}
                className="w-full max-h-[28rem] object-contain mx-auto"
              />
            </div>
          )}

          <div className="prose prose-slate max-w-none">
            <p className="text-slate-700 leading-relaxed whitespace-pre-line text-base">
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
                  className="w-full h-96"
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
      </article>
    </div>
  );
};
