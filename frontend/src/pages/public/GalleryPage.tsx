import React, { useCallback, useEffect, useState } from 'react';
import { Image as ImageIcon, RefreshCw, X, XCircle } from 'lucide-react';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { CAMPUS_PHOTOS, SCHOOL_INFO } from '../../constants/schoolInfo';
import { noticeService } from '../../services/noticeService';
import { GalleryItem } from '../../types/api';
import { extractErrorMessage, resolveMediaUrl } from '../../utils/format';

interface DisplayGalleryItem {
  id: string;
  src: string;
  alt: string;
  title: string;
  description?: string | null;
  category: string;
}

const VERIFIED_CAMPUS_GALLERY: DisplayGalleryItem[] = [
  {
    id: 'campus-hero',
    src: CAMPUS_PHOTOS.hero.src,
    alt: CAMPUS_PHOTOS.hero.alt,
    title: CAMPUS_PHOTOS.hero.title,
    description:
      'Panoramic view of the V. Nalini Vidyalaya campus and main building surrounded by greenery in Ambur.',
    category: 'Campus Grounds',
  },
  {
    id: 'campus-main-building',
    src: CAMPUS_PHOTOS.mainBuilding.src,
    alt: CAMPUS_PHOTOS.mainBuilding.alt,
    title: CAMPUS_PHOTOS.mainBuilding.title,
    description:
      'Three-storey main academic building housing classrooms and school administrative spaces.',
    category: 'Academic Blocks',
  },
  {
    id: 'campus-apj-block',
    src: CAMPUS_PHOTOS.apjBlock.src,
    alt: CAMPUS_PHOTOS.apjBlock.alt,
    title: CAMPUS_PHOTOS.apjBlock.title,
    description:
      'A.P.J. Block classroom wing overlooking open campus grounds for student assemblies and activities.',
    category: 'Academic Blocks',
  },
  {
    id: 'campus-entrance-gate',
    src: CAMPUS_PHOTOS.entranceGate.src,
    alt: CAMPUS_PHOTOS.entranceGate.alt,
    title: CAMPUS_PHOTOS.entranceGate.title,
    description: `Main entrance archway welcoming students and visitors at ${SCHOOL_INFO.address}.`,
    category: 'Campus Entrance',
  },
];

function isDemoGalleryItem(item: GalleryItem): boolean {
  const title = (item.title || '').trim();
  const desc = (item.description || '').trim();
  const lowerTitle = title.toLowerCase();
  const lowerDesc = desc.toLowerCase();

  if (lowerTitle.startsWith('[demo]') || lowerDesc.startsWith('[demo]')) {
    return true;
  }
  if (
    lowerTitle.includes('demonstration photograph placeholder') ||
    lowerDesc.includes('demonstration photograph placeholder')
  ) {
    return true;
  }
  return /\b(demo|demonstration|placeholder)\b/i.test(`${title} ${desc}`);
}

export const GalleryPage: React.FC = () => {
  const [uploadedItems, setUploadedItems] = useState<DisplayGalleryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>('All');
  const [previewItem, setPreviewItem] = useState<DisplayGalleryItem | null>(null);
  const [brokenImages, setBrokenImages] = useState<Record<string, boolean>>({});

  const loadGallery = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await noticeService.getPublicGallery();
      const verifiedUploads = data
        .filter((item) => !isDemoGalleryItem(item))
        .map((item) => ({
          id: item.id,
          src: resolveMediaUrl(item.media.public_url) || '',
          alt: item.title,
          title: item.title,
          description: item.description,
          category: item.category || 'Campus Life',
        }))
        .filter((item) => Boolean(item.src));
      setUploadedItems(verifiedUploads);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load additional gallery photographs.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadGallery();
  }, [loadGallery]);

  useEffect(() => {
    if (!previewItem) return;
    const onKeyDown = (evt: KeyboardEvent) => {
      if (evt.key === 'Escape') {
        setPreviewItem(null);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [previewItem]);

  const allItems = [...VERIFIED_CAMPUS_GALLERY, ...uploadedItems];
  const categories = ['All', ...Array.from(new Set(allItems.map((item) => item.category)))];
  const filtered =
    selectedCategory === 'All'
      ? allItems
      : allItems.filter((item) => item.category === selectedCategory);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      <div className="bg-gradient-to-br from-ivory-100 via-white to-orange-50/60 rounded-2xl p-7 sm:p-10 shadow-sm border border-amber-200/80 space-y-3">
        <p className="text-xs font-bold uppercase tracking-widest text-orange-600">
          {SCHOOL_INFO.shortName} • {SCHOOL_INFO.location}
        </p>
        <h1 className="font-serif text-3xl sm:text-4xl font-bold text-navy-950">
          Campus Photo Gallery
        </h1>
        <p className="text-slate-600 leading-relaxed max-w-3xl">
          Photographs of our school campus, academic buildings, A.P.J. Block, and entrance archway
          in Ambur, along with official photographs published by the school administration.
        </p>
      </div>

      {categories.length > 1 && (
        <div className="flex flex-wrap gap-2" role="group" aria-label="Filter gallery by category">
          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setSelectedCategory(cat)}
              className={`px-4 py-1.5 rounded-full text-xs font-semibold transition-colors ${
                selectedCategory === cat
                  ? 'bg-orange-600 text-white shadow-sm'
                  : 'bg-white border border-slate-200 text-slate-700 hover:bg-orange-50 hover:text-orange-700 hover:border-orange-200'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      )}

      {loading && <LoadingSpinner label="Checking for newly published gallery photos..." />}

      {error && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <XCircle className="h-5 w-5 text-rose-600 shrink-0" />
            <p className="text-sm font-medium text-rose-900">{error}</p>
          </div>
          <button
            type="button"
            onClick={loadGallery}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-rose-700 text-white text-xs font-semibold hover:bg-rose-800 transition-colors"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      )}

      {filtered.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-10 text-center text-slate-600">
          <ImageIcon className="h-8 w-8 mx-auto text-slate-400 mb-2" />
          No gallery photographs match this category.
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {filtered.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setPreviewItem(item)}
              className="group text-left bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md hover:border-orange-200 transition-all"
            >
              {item.src && !brokenImages[item.id] ? (
                <div className="aspect-[16/10] w-full overflow-hidden bg-slate-100">
                  <img
                    src={item.src}
                    alt={item.alt}
                    loading="lazy"
                    onError={() =>
                      setBrokenImages((prev) => ({ ...prev, [item.id]: true }))
                    }
                    className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-300"
                  />
                </div>
              ) : (
                <div className="w-full aspect-[16/10] bg-slate-100 flex items-center justify-center text-slate-400">
                  <ImageIcon className="h-8 w-8" />
                </div>
              )}
              <div className="p-4">
                <span className="text-[11px] font-bold uppercase tracking-wider text-orange-600">
                  {item.category}
                </span>
                <h2 className="font-serif font-bold text-navy-950 mt-1 group-hover:text-orange-700 transition-colors">
                  {item.title}
                </h2>
                {item.description && (
                  <p className="text-xs text-slate-600 mt-1 line-clamp-2">{item.description}</p>
                )}
              </div>
            </button>
          ))}
        </div>
      )}

      {previewItem && (
        <div
          className="fixed inset-0 z-50 bg-slate-900/45 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="gallery-lightbox-title"
          onClick={() => setPreviewItem(null)}
        >
          <div
            className="bg-white rounded-2xl max-w-4xl w-full overflow-hidden shadow-2xl border border-slate-200"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between gap-4 px-5 py-3.5 border-b border-slate-200 bg-ivory-100/70">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-orange-600">
                  {previewItem.category}
                </span>
                <h3
                  id="gallery-lightbox-title"
                  className="font-serif font-bold text-navy-950 text-base sm:text-lg"
                >
                  {previewItem.title}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setPreviewItem(null)}
                aria-label="Close photo preview"
                className="p-2 rounded-lg text-slate-500 hover:text-slate-900 hover:bg-orange-50 transition-colors"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="bg-ivory-50 flex items-center justify-center p-2">
              <img
                src={previewItem.src}
                alt={previewItem.alt}
                className="w-full max-h-[72vh] object-contain rounded-lg"
              />
            </div>
            {previewItem.description && (
              <div className="px-5 py-3.5 bg-white border-t border-slate-200 text-sm text-slate-600">
                {previewItem.description}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
