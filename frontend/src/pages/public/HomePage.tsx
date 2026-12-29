import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Award,
  BookOpen,
  Building2,
  CheckCircle2,
  ExternalLink,
  Mail,
  MapPin,
  RefreshCw,
  Users,
  XCircle,
} from 'lucide-react';
import { NoticeCard } from '../../components/public/NoticeCard';
import { NoticeDetailModal } from '../../components/public/NoticeDetailModal';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { CAMPUS_PHOTOS, SCHOOL_INFO, isPlaceholderText } from '../../constants/schoolInfo';
import { noticeService } from '../../services/noticeService';
import { NoticePublic, SchoolProfile } from '../../types/api';
import { extractErrorMessage } from '../../utils/format';

function pickVerifiedText(value: string | null | undefined, fallback: string): string {
  const trimmed = value?.trim();
  if (!trimmed || isPlaceholderText(trimmed)) {
    return fallback;
  }
  return trimmed;
}

const INSTITUTIONAL_PILLARS = [
  'Structured Tamil Nadu Matriculation curriculum from foundational to higher secondary stages',
  'Focused academic mentoring, disciplined study habits, and moral character formation',
  'Timely parent-school communication through the live Digital Notice Board',
  'Safe, green, and spacious campus environment in Ambur, Tirupattur District',
];

const OVERVIEW_LINKS = [
  {
    icon: BookOpen,
    title: 'Academics',
    desc: 'Structured Matriculation stages, core subject streams, and continuous student assessment.',
    to: '/academics',
  },
  {
    icon: Building2,
    title: 'Infrastructure',
    desc: 'Main academic building, A.P.J. Block classroom wing, and open campus grounds.',
    to: '/infrastructure',
  },
  {
    icon: Users,
    title: 'Faculty',
    desc: 'Dedicated teaching departments committed to clarity, care, and student progress.',
    to: '/faculty',
  },
  {
    icon: Award,
    title: 'Achievements',
    desc: 'Official academic, sports, and co-curricular honors published by school leadership.',
    to: '/achievements',
  },
];

export const HomePage: React.FC = () => {
  const [latestNotices, setLatestNotices] = useState<NoticePublic[]>([]);
  const [profile, setProfile] = useState<SchoolProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [noticesError, setNoticesError] = useState<string | null>(null);
  const [selectedNotice, setSelectedNotice] = useState<NoticePublic | null>(null);

  const loadHomeData = useCallback(async () => {
    setLoading(true);
    setNoticesError(null);
    try {
      const [latestRes, profileRes] = await Promise.allSettled([
        noticeService.getPublicNotices({ page: 1, page_size: 4 }),
        noticeService.getSchoolProfile(),
      ]);

      if (latestRes.status === 'fulfilled') {
        setLatestNotices(latestRes.value.items);
      } else {
        setNoticesError(
          extractErrorMessage(
            latestRes.reason,
            'Unable to load school announcements from the server.'
          )
        );
      }
      if (profileRes.status === 'fulfilled') {
        setProfile(profileRes.value);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHomeData();
  }, [loadHomeData]);

  const overviewIntro = pickVerifiedText(
    profile?.introduction,
    'Located at Ramachandrapuram, Nariyambut Post in Ambur, V. Nalini Vidyalaya Matric Hr. Sec. School is committed to providing attentive classroom instruction, strong foundational values, and transparent communication with parents and students.'
  );

  return (
    <div>
      {/* Full-Width School Campus Hero Banner */}
      <section
        aria-label="V. Nalini Vidyalaya Matriculation School Campus"
        className="relative w-full min-h-[240px] sm:min-h-[360px] md:min-h-[460px] lg:min-h-[560px] xl:min-h-[640px] bg-ivory-100 border-b border-amber-200/70"
        style={{
          backgroundImage: "url('/nalinividiyalaiyapagebg.png')",
          backgroundSize: 'cover',
          backgroundPosition: 'center',
          backgroundRepeat: 'no-repeat',
        }}
      />

      {/* Latest School Announcements Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="flex flex-wrap items-end justify-between gap-4 mb-8">
          <div>
            <p className="text-xs font-bold uppercase tracking-widest text-orange-600 mb-1">
              Official Circulars &amp; Updates
            </p>
            <h2 className="font-serif text-2xl sm:text-3xl font-bold text-navy-950">
              Latest School Announcements
            </h2>
          </div>
          <Link
            to="/notices"
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-orange-700 hover:text-orange-800"
          >
            Browse All Notices
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {loading ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm">
            <LoadingSpinner label="Fetching published announcements..." />
          </div>
        ) : noticesError ? (
          <div className="bg-rose-50 border border-rose-200 rounded-xl p-6 text-center space-y-3">
            <XCircle className="h-7 w-7 text-rose-600 mx-auto" />
            <p className="text-sm font-semibold text-rose-900">{noticesError}</p>
            <button
              type="button"
              onClick={loadHomeData}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-rose-700 text-white text-xs font-semibold hover:bg-rose-800"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </button>
          </div>
        ) : latestNotices.length === 0 ? (
          <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-slate-600 shadow-sm">
            No published notices available right now. Check back shortly.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {latestNotices.slice(0, 3).map((notice) => (
              <NoticeCard key={notice.id} notice={notice} onSelect={setSelectedNotice} />
            ))}
          </div>
        )}
      </section>

      {/* About & Campus Overview */}
      <section className="bg-white border-y border-amber-100 py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-6 space-y-5">
              <p className="text-xs font-bold uppercase tracking-widest text-orange-600">
                About Our Institution
              </p>
              <h2 className="font-serif text-2xl sm:text-3xl font-bold text-navy-950">
                Commitment to Holistic Matriculation Education
              </h2>
              <p className="text-slate-600 leading-relaxed">{overviewIntro}</p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                {INSTITUTIONAL_PILLARS.map((point) => (
                  <div key={point} className="flex items-start gap-2.5 text-sm text-slate-700">
                    <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                    <span>{point}</span>
                  </div>
                ))}
              </div>

              <div className="pt-2">
                <Link
                  to="/about"
                  className="inline-flex items-center gap-2 text-sm font-semibold text-orange-700 hover:text-orange-800"
                >
                  Read More About {SCHOOL_INFO.shortName}
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </div>

            <div className="lg:col-span-6">
              <div className="rounded-2xl overflow-hidden border border-amber-200/80 shadow-md bg-white">
                <img
                  src={CAMPUS_PHOTOS.mainBuilding.src}
                  alt={CAMPUS_PHOTOS.mainBuilding.alt}
                  loading="lazy"
                  className="w-full aspect-[16/10] object-cover object-center"
                />
                <div className="px-5 py-3.5 bg-ivory-100 border-t border-amber-200/70 text-navy-950 flex items-center justify-between gap-4">
                  <span className="text-sm font-semibold">{CAMPUS_PHOTOS.mainBuilding.title}</span>
                  <span className="text-xs text-orange-700 font-semibold shrink-0">
                    {SCHOOL_INFO.location}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {OVERVIEW_LINKS.map((card) => {
              const Icon = card.icon;
              return (
                <Link
                  key={card.title}
                  to={card.to}
                  className="p-5 rounded-xl border border-slate-200 bg-ivory-50 hover:bg-white hover:shadow-md hover:border-orange-300 transition-all group"
                >
                  <Icon className="h-6 w-6 text-orange-600 mb-3 group-hover:text-orange-700 transition-colors" />
                  <h3 className="font-serif font-bold text-navy-950 mb-1">{card.title}</h3>
                  <p className="text-xs text-slate-600 leading-relaxed">{card.desc}</p>
                </Link>
              );
            })}
          </div>
        </div>
      </section>

      {/* Campus Highlights / Facilities Preview */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="flex flex-wrap items-end justify-between gap-4 mb-8">
          <div>
            <p className="text-xs font-bold uppercase tracking-widest text-orange-600 mb-1">
              Our Campus in Ambur
            </p>
            <h2 className="font-serif text-2xl sm:text-3xl font-bold text-navy-950">
              Campus Highlights &amp; Facilities
            </h2>
          </div>
          <div className="flex items-center gap-5">
            <Link
              to="/infrastructure"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-orange-700 hover:text-orange-800"
            >
              Infrastructure
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/gallery"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-orange-700 hover:text-orange-800"
            >
              View Gallery
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Link
            to="/infrastructure"
            className="group bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md hover:border-orange-200 transition-all"
          >
            <div className="aspect-[16/10] w-full overflow-hidden bg-slate-100">
              <img
                src={CAMPUS_PHOTOS.apjBlock.src}
                alt={CAMPUS_PHOTOS.apjBlock.alt}
                loading="lazy"
                className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-300"
              />
            </div>
            <div className="p-5 flex items-start justify-between gap-4">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-orange-600">
                  Academic Wing
                </span>
                <h3 className="font-serif text-lg font-bold text-navy-950 mt-0.5">
                  A.P.J. Block &amp; Open Grounds
                </h3>
                <p className="text-sm text-slate-600 mt-1">
                  Dedicated classroom wing opening onto spacious campus grounds for assemblies and
                  student activities.
                </p>
              </div>
              <ArrowRight className="h-5 w-5 text-orange-600 shrink-0 mt-1 group-hover:translate-x-0.5 transition-transform" />
            </div>
          </Link>

          <Link
            to="/gallery"
            className="group bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md hover:border-orange-200 transition-all"
          >
            <div className="aspect-[16/10] w-full overflow-hidden bg-slate-100">
              <img
                src={CAMPUS_PHOTOS.entranceGate.src}
                alt={CAMPUS_PHOTOS.entranceGate.alt}
                loading="lazy"
                className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-300"
              />
            </div>
            <div className="p-5 flex items-start justify-between gap-4">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-orange-600">
                  Campus Gateway
                </span>
                <h3 className="font-serif text-lg font-bold text-navy-950 mt-0.5">
                  Main School Entrance Archway
                </h3>
                <p className="text-sm text-slate-600 mt-1">
                  Welcoming main entrance at Ramachandrapuram, Nariyambut Post in Ambur. Explore more
                  campus photographs in our gallery.
                </p>
              </div>
              <ArrowRight className="h-5 w-5 text-orange-600 shrink-0 mt-1 group-hover:translate-x-0.5 transition-transform" />
            </div>
          </Link>
        </div>
      </section>

      {/* Verified Contact Strip */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-6">
        <div className="rounded-2xl bg-gradient-to-br from-ivory-100 via-white to-orange-50/70 text-slate-800 p-8 sm:p-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6 border border-amber-200/80 shadow-sm">
          <div className="space-y-3 max-w-2xl">
            <p className="text-xs font-bold uppercase tracking-widest text-orange-600">
              Visit or Reach Us
            </p>
            <h2 className="font-serif text-2xl font-bold text-navy-950">{SCHOOL_INFO.name}</h2>
            <div className="space-y-2 text-sm text-slate-700">
              <p className="flex items-start gap-2.5">
                <MapPin className="h-4 w-4 text-orange-600 shrink-0 mt-1" />
                <span>{SCHOOL_INFO.address}</span>
              </p>
              <p className="flex items-center gap-2.5">
                <Mail className="h-4 w-4 text-orange-600 shrink-0" />
                <a
                  href={`mailto:${SCHOOL_INFO.email}`}
                  className="hover:text-orange-600 transition-colors font-medium"
                >
                  {SCHOOL_INFO.email}
                </a>
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <a
              href={SCHOOL_INFO.mapsDirectionsUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-white hover:bg-orange-50 text-navy-900 font-semibold text-sm border border-amber-200 hover:border-orange-300 shadow-sm transition-colors"
            >
              Get Directions
              <ExternalLink className="h-4 w-4 text-orange-600" />
            </a>
            <Link
              to="/contact"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-orange-600 hover:bg-orange-700 text-white font-bold text-sm shadow-sm transition-colors"
            >
              Contact Us
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>

      <NoticeDetailModal notice={selectedNotice} onClose={() => setSelectedNotice(null)} />
    </div>
  );
};
