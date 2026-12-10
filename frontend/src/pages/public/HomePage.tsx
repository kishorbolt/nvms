import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Award,
  Bell,
  BookOpen,
  Building2,
  Calendar,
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
import { extractErrorMessage, formatDate } from '../../utils/format';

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
  const [featuredNotices, setFeaturedNotices] = useState<NoticePublic[]>([]);
  const [latestNotices, setLatestNotices] = useState<NoticePublic[]>([]);
  const [profile, setProfile] = useState<SchoolProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [noticesError, setNoticesError] = useState<string | null>(null);
  const [selectedNotice, setSelectedNotice] = useState<NoticePublic | null>(null);

  const loadHomeData = useCallback(async () => {
    setLoading(true);
    setNoticesError(null);
    try {
      const [featuredRes, latestRes, profileRes] = await Promise.allSettled([
        noticeService.getFeaturedNotices(3),
        noticeService.getPublicNotices({ page: 1, page_size: 4 }),
        noticeService.getSchoolProfile(),
      ]);

      if (featuredRes.status === 'fulfilled') {
        setFeaturedNotices(featuredRes.value);
      }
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

  const announcements = featuredNotices.length > 0 ? featuredNotices : latestNotices;

  const heroIntro = pickVerifiedText(
    profile?.tagline,
    'Nurturing strong academic foundations, ethical character, and disciplined learning in Ambur. Stay connected with official school circulars and announcements through our Digital Notice Board.'
  );

  const overviewIntro = pickVerifiedText(
    profile?.introduction,
    'Located at Ramachandrapuram, Nariyambut Post in Ambur, V. Nalini Vidyalaya Matric Hr. Sec. School is committed to providing attentive classroom instruction, strong foundational values, and transparent communication with parents and students.'
  );

  return (
    <div>
      {/* Full-Width Campus Hero */}
      <section className="relative overflow-hidden bg-navy-950 text-white">
        <img
          src={CAMPUS_PHOTOS.hero.src}
          alt={CAMPUS_PHOTOS.hero.alt}
          loading="eager"
          decoding="async"
          className="absolute inset-0 h-full w-full object-cover object-center"
        />
        <div
          aria-hidden="true"
          className="absolute inset-0 bg-gradient-to-r from-navy-950/90 via-navy-950/75 to-navy-900/55"
        />

        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-24 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-semibold bg-navy-950/70 text-amber-300 border border-amber-400/40 shadow-sm">
              <MapPin className="h-3.5 w-3.5 text-amber-400" />
              {SCHOOL_INFO.location}
            </span>

            <h1 className="font-serif text-3xl sm:text-5xl font-bold tracking-tight leading-tight text-white drop-shadow-sm">
              <span className="block">V. NALINI VIDYALAYA</span>
              <span className="block text-amber-300 mt-1 text-2xl sm:text-4xl">
                MATRIC HR. SEC. SCHOOL
              </span>
            </h1>

            <p className="text-base sm:text-lg text-slate-100 max-w-2xl leading-relaxed drop-shadow-sm">
              {heroIntro}
            </p>

            <div className="flex flex-wrap items-center gap-3.5 pt-2">
              <Link
                to="/about"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-amber-500 hover:bg-amber-600 text-navy-950 font-bold text-sm shadow-md transition-colors"
              >
                Explore Our School
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/contact"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-navy-950/75 hover:bg-navy-900 text-white font-semibold text-sm border border-white/30 transition-colors"
              >
                Contact Us
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="bg-navy-950/85 border border-white/20 rounded-2xl p-6 shadow-2xl space-y-4">
              <div className="flex items-center justify-between border-b border-white/15 pb-3">
                <h2 className="font-serif text-lg font-bold text-white flex items-center gap-2">
                  <Bell className="h-5 w-5 text-amber-400" />
                  Live Bulletin Highlights
                </h2>
                <Link
                  to="/notices"
                  className="text-xs font-semibold text-amber-300 hover:text-amber-200 hover:underline"
                >
                  View All Notices
                </Link>
              </div>

              {loading ? (
                <p className="text-sm text-slate-200 py-4">Loading live school notices...</p>
              ) : noticesError && announcements.length === 0 ? (
                <p className="text-sm text-amber-200 py-4">{noticesError}</p>
              ) : announcements.length === 0 ? (
                <p className="text-sm text-slate-200 py-4">
                  No active announcements published at present.
                </p>
              ) : (
                <ul className="space-y-3">
                  {announcements.slice(0, 3).map((item) => (
                    <li key={item.id}>
                      <button
                        type="button"
                        onClick={() => setSelectedNotice(item)}
                        className="w-full text-left p-3.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 transition-colors"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[11px] font-semibold uppercase tracking-wide text-amber-300">
                            {item.category.name}
                          </span>
                          <span className="text-[11px] text-slate-300 inline-flex items-center gap-1">
                            <Calendar className="h-3 w-3" />
                            {formatDate(item.published_at || item.created_at)}
                          </span>
                        </div>
                        <p className="text-sm font-semibold text-white line-clamp-1 mt-1">
                          {item.title}
                        </p>
                      </button>
                    </li>
                  ))}
                </ul>
              )}

              <Link
                to="/notices"
                className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-xs font-semibold text-amber-300 border border-white/15 transition-colors"
              >
                Open Digital Notice Board
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Latest School Announcements Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="flex flex-wrap items-end justify-between gap-4 mb-8">
          <div>
            <p className="text-xs font-bold uppercase tracking-widest text-amber-700 mb-1">
              Official Circulars &amp; Updates
            </p>
            <h2 className="font-serif text-2xl sm:text-3xl font-bold text-slate-900">
              Latest School Announcements
            </h2>
          </div>
          <Link
            to="/notices"
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-navy-800 hover:text-navy-600"
          >
            Browse All Notices
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {loading ? (
          <LoadingSpinner label="Fetching published announcements..." />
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
          <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-slate-600">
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
      <section className="bg-white border-y border-slate-200 py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-6 space-y-5">
              <p className="text-xs font-bold uppercase tracking-widest text-amber-700">
                About Our Institution
              </p>
              <h2 className="font-serif text-2xl sm:text-3xl font-bold text-slate-900">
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
                  className="inline-flex items-center gap-2 text-sm font-semibold text-navy-800 hover:text-navy-600"
                >
                  Read More About {SCHOOL_INFO.shortName}
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </div>

            <div className="lg:col-span-6">
              <div className="rounded-2xl overflow-hidden border border-slate-200 shadow-md bg-slate-100">
                <img
                  src={CAMPUS_PHOTOS.mainBuilding.src}
                  alt={CAMPUS_PHOTOS.mainBuilding.alt}
                  loading="lazy"
                  className="w-full aspect-[16/10] object-cover"
                />
                <div className="px-5 py-3.5 bg-navy-950 text-white flex items-center justify-between gap-4">
                  <span className="text-sm font-medium">{CAMPUS_PHOTOS.mainBuilding.title}</span>
                  <span className="text-xs text-amber-300 font-semibold shrink-0">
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
                  className="p-5 rounded-xl border border-slate-200 bg-slate-50 hover:bg-white hover:shadow-md hover:border-navy-200 transition-all group"
                >
                  <Icon className="h-6 w-6 text-navy-800 mb-3 group-hover:text-amber-600 transition-colors" />
                  <h3 className="font-serif font-bold text-slate-900 mb-1">{card.title}</h3>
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
            <p className="text-xs font-bold uppercase tracking-widest text-amber-700 mb-1">
              Our Campus in Ambur
            </p>
            <h2 className="font-serif text-2xl sm:text-3xl font-bold text-slate-900">
              Campus Highlights &amp; Facilities
            </h2>
          </div>
          <div className="flex items-center gap-5">
            <Link
              to="/infrastructure"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-navy-800 hover:text-navy-600"
            >
              Infrastructure
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/gallery"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-navy-800 hover:text-navy-600"
            >
              View Gallery
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Link
            to="/infrastructure"
            className="group bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md hover:border-navy-200 transition-all"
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
                <span className="text-[11px] font-bold uppercase tracking-wider text-amber-700">
                  Academic Wing
                </span>
                <h3 className="font-serif text-lg font-bold text-slate-900 mt-0.5">
                  A.P.J. Block &amp; Open Grounds
                </h3>
                <p className="text-sm text-slate-600 mt-1">
                  Dedicated classroom wing opening onto spacious campus grounds for assemblies and
                  student activities.
                </p>
              </div>
              <ArrowRight className="h-5 w-5 text-navy-700 shrink-0 mt-1 group-hover:translate-x-0.5 transition-transform" />
            </div>
          </Link>

          <Link
            to="/gallery"
            className="group bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md hover:border-navy-200 transition-all"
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
                <span className="text-[11px] font-bold uppercase tracking-wider text-amber-700">
                  Campus Gateway
                </span>
                <h3 className="font-serif text-lg font-bold text-slate-900 mt-0.5">
                  Main School Entrance Archway
                </h3>
                <p className="text-sm text-slate-600 mt-1">
                  Welcoming main entrance at Ramachandrapuram, Nariyambut Post in Ambur. Explore more
                  campus photographs in our gallery.
                </p>
              </div>
              <ArrowRight className="h-5 w-5 text-navy-700 shrink-0 mt-1 group-hover:translate-x-0.5 transition-transform" />
            </div>
          </Link>
        </div>
      </section>

      {/* Verified Contact Strip */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-6">
        <div className="rounded-2xl bg-navy-900 text-white p-8 sm:p-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6 border border-navy-800 shadow-lg">
          <div className="space-y-3 max-w-2xl">
            <p className="text-xs font-bold uppercase tracking-widest text-amber-300">
              Visit or Reach Us
            </p>
            <h2 className="font-serif text-2xl font-bold text-white">{SCHOOL_INFO.name}</h2>
            <div className="space-y-2 text-sm text-slate-200">
              <p className="flex items-start gap-2.5">
                <MapPin className="h-4 w-4 text-amber-400 shrink-0 mt-1" />
                <span>{SCHOOL_INFO.address}</span>
              </p>
              <p className="flex items-center gap-2.5">
                <Mail className="h-4 w-4 text-amber-400 shrink-0" />
                <a
                  href={`mailto:${SCHOOL_INFO.email}`}
                  className="hover:text-amber-300 transition-colors font-medium"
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
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-white/10 hover:bg-white/20 text-white font-semibold text-sm border border-white/25 transition-colors"
            >
              Get Directions
              <ExternalLink className="h-4 w-4 text-amber-300" />
            </a>
            <Link
              to="/contact"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-amber-500 hover:bg-amber-600 text-navy-950 font-bold text-sm transition-colors"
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
