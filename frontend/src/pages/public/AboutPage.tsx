import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, BookOpen, Compass, Eye, MapPin, ShieldCheck, Target } from 'lucide-react';
import { CAMPUS_PHOTOS, SCHOOL_INFO, isPlaceholderText } from '../../constants/schoolInfo';
import { noticeService } from '../../services/noticeService';
import { SchoolProfile } from '../../types/api';

function pickVerifiedText(value: string | null | undefined, fallback: string): string {
  const trimmed = value?.trim();
  if (!trimmed || isPlaceholderText(trimmed)) {
    return fallback;
  }
  return trimmed;
}

export const AboutPage: React.FC = () => {
  const [profile, setProfile] = useState<SchoolProfile | null>(null);

  useEffect(() => {
    noticeService.getSchoolProfile().then(setProfile).catch(() => {});
  }, []);

  const introduction = pickVerifiedText(
    profile?.introduction,
    'Located at Ramachandrapuram, Nariyambut Post in Ambur, V. Nalini Vidyalaya Matric Hr. Sec. School is dedicated to nurturing disciplined learners with strong academic fundamentals, ethical values, and a supportive school community.'
  );

  const vision = pickVerifiedText(
    profile?.vision,
    'To empower students with strong academic foundations, critical thinking, and ethical character so they grow into responsible, confident citizens.'
  );

  const mission = pickVerifiedText(
    profile?.mission,
    'To deliver attentive classroom instruction under the Tamil Nadu Matriculation framework, encourage co-curricular curiosity, and maintain transparent communication with families.'
  );

  const principalHeading = pickVerifiedText(profile?.principal_name, 'Office of the Principal');

  const principalMessage = pickVerifiedText(
    profile?.principal_message,
    'Welcome to V. Nalini Vidyalaya Matric Hr. Sec. School. Our campus and Digital Notice Board work together to keep students, parents, and teachers closely connected with timely circulars, schedules, and academic updates.'
  );

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-12">
      {/* Institutional Overview with Main Building Photo */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-10 shadow-sm grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-6 space-y-4">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-navy-50 text-navy-800 border border-navy-100">
            <MapPin className="h-3.5 w-3.5 text-amber-600" />
            {SCHOOL_INFO.location}
          </span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold text-slate-900 leading-tight">
            About {SCHOOL_INFO.name}
          </h1>
          <p className="text-slate-600 leading-relaxed">{introduction}</p>
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Link
              to="/academics"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-navy-900 hover:bg-navy-800 text-white text-sm font-semibold transition-colors"
            >
              <BookOpen className="h-4 w-4 text-amber-300" />
              Explore Academics
            </Link>
            <Link
              to="/notices"
              className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl border border-slate-300 hover:bg-slate-50 text-slate-800 text-sm font-semibold transition-colors"
            >
              Digital Notice Board
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>

        <div className="lg:col-span-6">
          <div className="rounded-2xl overflow-hidden border border-slate-200 shadow-sm bg-slate-100">
            <img
              src={CAMPUS_PHOTOS.mainBuilding.src}
              alt={CAMPUS_PHOTOS.mainBuilding.alt}
              loading="eager"
              className="w-full aspect-[16/10] object-cover"
            />
            <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 flex items-center justify-between gap-3">
              <span className="text-xs font-semibold text-navy-900">
                {CAMPUS_PHOTOS.mainBuilding.title}
              </span>
              <span className="text-xs text-slate-500">{SCHOOL_INFO.shortName}</span>
            </div>
          </div>
        </div>
      </section>

      {/* Vision & Mission */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-3">
          <div className="h-11 w-11 rounded-xl bg-navy-50 text-navy-800 flex items-center justify-center">
            <Eye className="h-6 w-6" />
          </div>
          <h2 className="font-serif text-xl font-bold text-slate-900">Our Vision</h2>
          <p className="text-sm sm:text-base text-slate-600 leading-relaxed">{vision}</p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-3">
          <div className="h-11 w-11 rounded-xl bg-amber-50 text-amber-700 flex items-center justify-center">
            <Target className="h-6 w-6" />
          </div>
          <h2 className="font-serif text-xl font-bold text-slate-900">Our Mission</h2>
          <p className="text-sm sm:text-base text-slate-600 leading-relaxed">{mission}</p>
        </div>
      </section>

      {/* Principal's Message & Institutional Commitment */}
      <section className="bg-navy-900 text-white rounded-2xl p-8 sm:p-10 grid grid-cols-1 md:grid-cols-12 gap-8 items-center border border-navy-800">
        <div className="md:col-span-8 space-y-3">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-amber-300">
            <Compass className="h-4 w-4" />
            Principal&apos;s Message
          </span>
          <h2 className="font-serif text-2xl font-bold text-white">{principalHeading}</h2>
          <p className="text-sm sm:text-base text-slate-200 leading-relaxed">{principalMessage}</p>
        </div>

        <div className="md:col-span-4 bg-white/10 rounded-xl p-5 border border-white/15 space-y-2.5 text-xs sm:text-sm text-slate-200">
          <p className="font-semibold text-white flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-amber-400 shrink-0" />
            Campus &amp; Communication
          </p>
          <p className="leading-relaxed">
            Official school notices, exam timetables, and academic circulars are published directly
            by school administration on our Digital Notice Board.
          </p>
          <Link
            to="/contact"
            className="inline-flex items-center gap-1.5 text-amber-300 hover:text-amber-200 font-semibold pt-1"
          >
            Reach School Office
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </section>
    </div>
  );
};
