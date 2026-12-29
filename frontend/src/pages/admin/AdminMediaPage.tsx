import React, { useCallback, useEffect, useState } from 'react';
import { ExternalLink, FileText, Image as ImageIcon, RefreshCw, Trash2, Upload } from 'lucide-react';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationControls } from '../../components/common/PaginationControls';
import { mediaService } from '../../services/mediaService';
import { MediaAsset, MediaType, PaginationMeta } from '../../types/api';
import { extractErrorMessage, formatDate, formatFileSize, resolveMediaUrl } from '../../utils/format';

export const AdminMediaPage: React.FC = () => {
  const [items, setItems] = useState<MediaAsset[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 12,
    total_items: 0,
    total_pages: 0,
    has_next: false,
    has_prev: false,
  });
  const [typeFilter, setTypeFilter] = useState<MediaType | ''>('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [brokenImages, setBrokenImages] = useState<Record<string, boolean>>({});

  const loadMedia = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await mediaService.listMedia({
        page,
        page_size: 12,
        media_type: typeFilter,
      });
      setItems(res.items);
      setMeta(res.meta);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load media assets.'));
    } finally {
      setLoading(false);
    }
  }, [page, typeFilter]);

  useEffect(() => {
    loadMedia();
  }, [loadMedia]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await mediaService.uploadMedia(file);
      await loadMedia();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to upload media file.'));
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleDelete = async (media: MediaAsset) => {
    if (!window.confirm(`Delete "${media.original_filename}"?`)) return;
    setError(null);
    try {
      await mediaService.deleteMedia(media.id);
      await loadMedia();
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to delete media file.'));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-serif text-2xl font-bold text-slate-900">Media Library</h2>
          <p className="text-sm text-slate-600">
            Manage uploaded notice images and PDF circulars stored via the backend media provider.
          </p>
        </div>

        <label className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-orange-600 hover:bg-orange-700 text-white text-sm font-semibold cursor-pointer shadow-sm transition-colors">
          <Upload className="h-4 w-4" />
          {uploading ? 'Uploading...' : 'Upload Image / PDF'}
          <input
            type="file"
            accept=".jpg,.jpeg,.png,.webp,.pdf"
            onChange={handleUpload}
            disabled={uploading}
            className="hidden"
          />
        </label>
      </div>

      {error && (
        <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-800 flex flex-wrap items-center justify-between gap-3">
          <span>{error}</span>
          <button
            type="button"
            onClick={loadMedia}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-700 text-white text-xs font-semibold hover:bg-rose-800"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      )}

      <div className="flex gap-2">
        {(['', 'IMAGE', 'PDF'] as const).map((t) => (
          <button
            key={t || 'ALL'}
            type="button"
            onClick={() => {
              setPage(1);
              setTypeFilter(t);
            }}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
              typeFilter === t
                ? 'bg-orange-600 text-white border-orange-600'
                : 'bg-white text-slate-700 border-slate-200 hover:bg-orange-50 hover:text-orange-700'
            }`}
          >
            {t === '' ? 'All Media' : t === 'IMAGE' ? 'Images' : 'PDF Documents'}
          </button>
        ))}
      </div>

      {loading ? (
        <LoadingSpinner label="Loading media library..." />
      ) : items.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-10 text-center text-sm text-slate-500">
          No uploaded media files found.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {items.map((media) => {
              const url = resolveMediaUrl(media.public_url) || '';
              return (
                <div
                  key={media.id}
                  className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm flex flex-col"
                >
                  {media.media_type === 'IMAGE' ? (
                    brokenImages[media.id] ? (
                      <div className="w-full h-40 bg-slate-100 flex flex-col items-center justify-center text-slate-400 gap-1.5">
                        <ImageIcon className="h-8 w-8" />
                        <span className="text-xs">Image unavailable</span>
                      </div>
                    ) : (
                      <img
                        src={url}
                        alt={media.original_filename}
                        onError={() =>
                          setBrokenImages((prev) => ({ ...prev, [media.id]: true }))
                        }
                        className="w-full h-40 object-cover bg-slate-100"
                      />
                    )
                  ) : (
                    <div className="w-full h-40 bg-rose-50 flex flex-col items-center justify-center text-rose-700 gap-2">
                      <FileText className="h-10 w-10" />
                      <span className="text-xs font-semibold">PDF Document</span>
                    </div>
                  )}

                  <div className="p-4 flex-1 flex flex-col justify-between gap-3">
                    <div>
                      <p className="text-sm font-semibold text-slate-900 truncate">
                        {media.original_filename}
                      </p>
                      <p className="text-xs text-slate-500 mt-0.5 flex items-center gap-1.5">
                        {media.media_type === 'IMAGE' ? (
                          <ImageIcon className="h-3.5 w-3.5" />
                        ) : (
                          <FileText className="h-3.5 w-3.5" />
                        )}
                        {formatFileSize(media.file_size)} • {formatDate(media.created_at)}
                      </p>
                    </div>

                    <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                      <a
                        href={url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-semibold text-navy-700 hover:underline"
                      >
                        Open File
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                      <button
                        type="button"
                        onClick={() => handleDelete(media)}
                        className="p-1.5 rounded-lg text-rose-600 hover:bg-rose-50"
                        title="Delete media"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
          <PaginationControls meta={meta} onPageChange={setPage} />
        </>
      )}
    </div>
  );
};
