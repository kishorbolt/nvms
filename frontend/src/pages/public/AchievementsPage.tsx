import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Award, Bell, Medal, ShieldCheck, Star } from 'lucide-react';
import { SCHOOL_INFO } from '../../constants/schoolInfo';

const ACHIEVEMENT_AREAS = [
  {
    icon: Award,
    category: 'Academic Excellence',
    title: 'Matriculation & Higher Secondary Recognition',
    description:
      'Board examination distinctions, subject merits, and scholarly recognitions verified by the school office.',
  },
  {
    icon: Medal,
    category: 'Sports & Athletics',
    title: 'Zonal & District Sports Participation',
    description:
      'Track and field events, team sports milestones, and annual athletics honors earned by students.',
  },
  {
    icon: Star,
    category: 'Co-Curricular & Cultural',
    title: 'Literary, Science & Cultural Honors',
    description:
      'Student participation and awards in exhibitions, elocution, essay writing, and cultural programs.',
  },
];

export const AchievementsPage: React.FC = () => {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-10">
      {/* Page Header */}
      <div className="bg-gradient-to-br from-navy-950 via-navy-900 to-navy-800 text-white rounded-2xl p-7 sm:p-10 shadow-md border border-navy-800">
        <div className="space-y-3 max-w-3xl">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-500/15 text-amber-300 border border-amber-400/30">
            <Award className="h-3.5 w-3.5" />
            Honors &amp; Milestones
          </span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold tracking-tight">
            School &amp; Student Achievements
          </h1>
          <p className="text-slate-200 text-sm sm:text-base leading-relaxed">
            Celebrating student diligence, sportsmanship, and holistic growth across academics and
            co-curricular pursuits at {SCHOOL_INFO.name}.
          </p>
        </div>
      </div>

      {/* Official Publication State */}
      <div className="bg-navy-50 border border-navy-200 rounded-2xl p-6 sm:p-7 flex flex-col sm:flex-row sm:items-center justify-between gap-5">
        <div className="flex items-start gap-4 max-w-2xl">
          <div className="h-11 w-11 rounded-xl bg-navy-900 text-amber-300 flex items-center justify-center shrink-0">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div className="space-y-1">
            <h2 className="font-serif text-lg font-bold text-navy-950">
              Official Honors &amp; Results Archive
            </h2>
            <p className="text-sm text-slate-700 leading-relaxed">
              Verified academic, sports, and co-curricular honors will be published here by the
              school administration.
            </p>
          </div>
        </div>
        <Link
          to="/notices"
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-navy-900 hover:bg-navy-800 text-white text-sm font-semibold shrink-0 transition-colors"
        >
          <Bell className="h-4 w-4 text-amber-300" />
          School Announcements
          <ArrowRight className="h-4 w-4 text-amber-300" />
        </Link>
      </div>

      {/* Achievement Pillars */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {ACHIEVEMENT_AREAS.map((item) => {
          const Icon = item.icon;
          return (
            <div
              key={item.title}
              className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm hover:border-navy-200 transition-colors space-y-3"
            >
              <div className="h-11 w-11 rounded-xl bg-amber-50 text-amber-700 border border-amber-200/70 flex items-center justify-center">
                <Icon className="h-6 w-6" />
              </div>
              <p className="text-xs font-bold uppercase tracking-wider text-navy-700">
                {item.category}
              </p>
              <h3 className="font-serif text-lg font-bold text-navy-950">{item.title}</h3>
              <p className="text-sm text-slate-600 leading-relaxed">{item.description}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
};
