import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, BookOpen, GraduationCap, ShieldCheck, Users } from 'lucide-react';
import { SCHOOL_INFO } from '../../constants/schoolInfo';

const DEPARTMENTS = [
  {
    dept: 'Department of Languages (Tamil & English)',
    note: 'Focused on reading comprehension, grammar, communication skills, and literary appreciation across all grade levels.',
  },
  {
    dept: 'Department of Mathematics',
    note: 'Guiding analytical thinking, numeracy, and structured problem-solving from foundational classes through board examinations.',
  },
  {
    dept: 'Department of Sciences',
    note: 'Supporting Physics, Chemistry, and Biological Science instruction through conceptual clarity and practical inquiry.',
  },
  {
    dept: 'Department of Social Sciences & Computer Studies',
    note: 'Fostering civic awareness, history, geography, and foundational computer literacy.',
  },
  {
    dept: 'Kindergarten & Primary Education',
    note: 'Early childhood and primary educators nurturing foundational learning habits and attentive student care.',
  },
  {
    dept: 'Physical Education & Co-Curricular Activities',
    note: 'Encouraging physical fitness, sportsmanship, discipline, and balanced student participation.',
  },
];

export const FacultyPage: React.FC = () => {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-10">
      {/* Page Header */}
      <div className="bg-gradient-to-br from-ivory-100 via-white to-orange-50/60 text-slate-800 rounded-2xl p-7 sm:p-10 shadow-sm border border-amber-200/80">
        <div className="space-y-3 max-w-3xl">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-orange-50 text-orange-700 border border-orange-200">
            <Users className="h-3.5 w-3.5 text-orange-600" />
            Academic Wings &amp; Departments
          </span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold tracking-tight text-navy-950">
            Faculty &amp; Academic Departments
          </h1>
          <p className="text-slate-600 text-sm sm:text-base leading-relaxed">
            Academic instruction at {SCHOOL_INFO.name} is organized across dedicated subject
            departments committed to steady academic guidance and student well-being.
          </p>
        </div>
      </div>

      {/* Official Directory Notice */}
      <div className="bg-ivory-100 border border-amber-200/80 rounded-2xl p-6 sm:p-7 flex flex-col sm:flex-row sm:items-center justify-between gap-5">
        <div className="flex items-start gap-4 max-w-2xl">
          <div className="h-11 w-11 rounded-xl bg-white border border-orange-200 text-orange-600 flex items-center justify-center shrink-0 shadow-sm">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div className="space-y-1">
            <h2 className="font-serif text-lg font-bold text-navy-950">
              Official Faculty Directory
            </h2>
            <p className="text-sm text-slate-700 leading-relaxed">
              Faculty directory details are maintained and published by the school administration.
            </p>
          </div>
        </div>
        <Link
          to="/contact"
          className="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl bg-orange-600 hover:bg-orange-700 text-white text-sm font-semibold shrink-0 transition-colors shadow-sm"
        >
          Contact School Office
          <ArrowRight className="h-4 w-4" />
        </Link>
      </div>

      {/* Department Structure */}
      <div className="space-y-4">
        <div className="flex items-center gap-2 text-navy-950">
          <BookOpen className="h-5 w-5 text-orange-600" />
          <h2 className="font-serif text-xl sm:text-2xl font-bold">Academic Departments</h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {DEPARTMENTS.map((item) => (
            <div
              key={item.dept}
              className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm hover:border-orange-200 transition-colors space-y-3"
            >
              <div className="h-10 w-10 rounded-lg bg-orange-50 text-orange-600 border border-orange-200/80 flex items-center justify-center">
                <GraduationCap className="h-5 w-5" />
              </div>
              <h3 className="font-serif text-lg font-bold text-navy-950">{item.dept}</h3>
              <p className="text-sm text-slate-600 leading-relaxed">{item.note}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
