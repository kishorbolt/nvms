import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bell,
  BookOpen,
  Calculator,
  FlaskConical,
  Globe2,
  GraduationCap,
  Languages,
} from 'lucide-react';
import { SCHOOL_INFO } from '../../constants/schoolInfo';

const STAGES = [
  {
    stage: 'Kindergarten (LKG & UKG)',
    focus: 'Foundational Literacy & Activity-Based Learning',
    details:
      'Play-way pedagogy, phonics readiness, storytelling, motor-skill development, and early social habits in a supportive classroom environment.',
  },
  {
    stage: 'Primary Wing (Classes I – V)',
    focus: 'Core Language, Numeracy & Environmental Discovery',
    details:
      'Structured Tamil and English language fluency, foundational mathematics, environmental science, and value-based learning.',
  },
  {
    stage: 'Middle School (Classes VI – VIII)',
    focus: 'Conceptual Depth & Structured Inquiry',
    details:
      'Tamil Nadu Matriculation curriculum across Sciences, Mathematics, Social Studies, and Computer Fundamentals.',
  },
  {
    stage: 'High & Higher Secondary (Classes IX – XII)',
    focus: 'Board Preparation & Academic Mentorship',
    details:
      'Focused board examination preparation, periodic assessments, practical learning sessions, and guided academic counseling.',
  },
];

const ACADEMIC_PILLARS = [
  { icon: Languages, label: 'Languages (Tamil & English)' },
  { icon: Calculator, label: 'Mathematics' },
  { icon: FlaskConical, label: 'Science & Inquiry' },
  { icon: Globe2, label: 'Social Sciences' },
  { icon: BookOpen, label: 'Computer Education' },
];

export const AcademicsPage: React.FC = () => {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-10">
      {/* Page Header */}
      <div className="bg-gradient-to-br from-navy-950 via-navy-900 to-navy-800 text-white rounded-2xl p-7 sm:p-10 shadow-md border border-navy-800">
        <div className="space-y-3 max-w-3xl">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-500/15 text-amber-300 border border-amber-400/30">
            <GraduationCap className="h-3.5 w-3.5" />
            Tamil Nadu Matriculation Stream
          </span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold tracking-tight">
            Academics &amp; Learning Stages
          </h1>
          <p className="text-slate-200 text-sm sm:text-base leading-relaxed">
            {SCHOOL_INFO.name} follows a structured academic progression from Kindergarten through
            Higher Secondary, building strong subject fundamentals, disciplined study habits, and
            character formation.
          </p>
        </div>
      </div>

      {/* Learning Stages */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {STAGES.map((item, idx) => (
          <div
            key={item.stage}
            className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm hover:border-navy-200 transition-colors flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-xs font-bold uppercase tracking-wider text-amber-700">
                  Stage 0{idx + 1}
                </span>
              </div>
              <h2 className="font-serif text-xl font-bold text-navy-900">{item.stage}</h2>
              <p className="text-xs font-semibold text-amber-700 mt-1 mb-3">{item.focus}</p>
              <p className="text-sm text-slate-600 leading-relaxed">{item.details}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Core Subject Pillars */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm">
        <div className="mb-6">
          <p className="text-xs font-bold uppercase tracking-wider text-amber-700 mb-1">
            Curriculum Foundation
          </p>
          <h2 className="font-serif text-xl sm:text-2xl font-bold text-navy-950">
            Core Subject Pillars
          </h2>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          {ACADEMIC_PILLARS.map((pillar) => {
            const Icon = pillar.icon;
            return (
              <div
                key={pillar.label}
                className="p-5 rounded-xl bg-slate-50 border border-slate-200 text-center space-y-2.5 hover:border-navy-200 hover:bg-navy-50/40 transition-colors"
              >
                <div className="h-10 w-10 rounded-lg bg-navy-900 text-amber-300 flex items-center justify-center mx-auto">
                  <Icon className="h-5 w-5" />
                </div>
                <p className="text-xs font-semibold text-slate-800">{pillar.label}</p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Academic Calendars Notice Callout */}
      <div className="bg-navy-50 border border-navy-200 rounded-2xl p-6 sm:p-8 flex flex-col sm:flex-row sm:items-center justify-between gap-5">
        <div className="space-y-1.5 max-w-2xl">
          <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-navy-800">
            <Bell className="h-4 w-4 text-amber-600" />
            Academic Schedules &amp; Circulars
          </div>
          <h2 className="font-serif text-lg sm:text-xl font-bold text-navy-950">
            Academic Calendars &amp; Term Timetables
          </h2>
          <p className="text-sm text-slate-700 leading-relaxed">
            Detailed academic calendars, examination schedules, and official school circulars are
            published by the school administration via the Digital Notice Board.
          </p>
        </div>
        <Link
          to="/notices"
          className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-navy-900 hover:bg-navy-800 text-white text-sm font-semibold shrink-0 transition-colors shadow-sm"
        >
          View Digital Notice Board
          <ArrowRight className="h-4 w-4 text-amber-300" />
        </Link>
      </div>
    </div>
  );
};
