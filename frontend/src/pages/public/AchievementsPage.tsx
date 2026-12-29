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
      <div className="bg-gradient-to-br from-ivory-100 via-white to-orange-50/60 text-slate-800 rounded-2xl p-7 sm:p-10 shadow-sm border border-amber-200/80">
        <div className="space-y-3 max-w-3xl">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-orange-50 text-orange-700 border border-orange-200">
            <Award className="h-3.5 w-3.5 text-orange-600" />
            Honors &amp; Milestones
          </span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold tracking-tight text-navy-950">
            School &amp; Student Achievements
          </h1>
          <p className="text-slate-600 text-sm sm:text-base leading-relaxed">
            Celebrating student diligence, sportsmanship, and holistic growth across academics and
            co-curricular pursuits at {SCHOOL_INFO.name}.
          </p>
        </div>
      </div>

      {/* Official Publication State */}
      <div className="bg-ivory-100 border border-amber-200/80 rounded-2xl p-6 sm:p-7 flex flex-col sm:flex-row sm:items-center justify-between gap-5">
        <div className="flex items-start gap-4 max-w-2xl">
          <div className="h-11 w-11 rounded-xl bg-white border border-orange-200 text-orange-600 flex items-center justify-center shrink-0 shadow-sm">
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
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-orange-600 hover:bg-orange-700 text-white text-sm font-semibold shrink-0 transition-colors shadow-sm"
        >
          <Bell className="h-4 w-4" />
          School Announcements
          <ArrowRight className="h-4 w-4" />
        </Link>
      </div>

      {/* Achievement Pillars */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {ACHIEVEMENT_AREAS.map((item) => {
          const Icon = item.icon;
          return (
            <div
              key={item.title}
              className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm hover:border-orange-200 transition-colors space-y-3"
            >
              <div className="h-11 w-11 rounded-xl bg-orange-50 text-orange-600 border border-orange-200/70 flex items-center justify-center">
                <Icon className="h-6 w-6" />
              </div>
              <p className="text-xs font-bold uppercase tracking-wider text-orange-700">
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
