import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Building2, Info } from 'lucide-react';
import { CAMPUS_PHOTOS, SCHOOL_INFO } from '../../constants/schoolInfo';

const CAMPUS_FACILITIES = [
  {
    photo: CAMPUS_PHOTOS.mainBuilding,
    title: 'Main Academic Building',
    subtitle: 'Primary & Higher Secondary Classrooms',
    description:
      'Multi-storey main academic block providing dedicated classroom wings and administrative spaces for day-to-day instruction.',
  },
  {
    photo: CAMPUS_PHOTOS.apjBlock,
    title: 'A.P.J. Block Classroom Wing',
    subtitle: 'Dedicated Academic Wing',
    description:
      'Well-ventilated classroom wing overlooking the open campus grounds, supporting focused student learning.',
  },
  {
    photo: CAMPUS_PHOTOS.hero,
    title: 'Campus Grounds & Play Area',
    subtitle: 'Open Outdoor Environment',
    description:
      'Spacious green campus grounds framed by palm trees and surrounding hills for morning assemblies, recreation, and outdoor activities.',
  },
  {
    photo: CAMPUS_PHOTOS.entranceGate,
    title: 'Entrance Archway & School Transport Access',
    subtitle: 'Main Campus Gate',
    description:
      'Clearly marked school entrance archway facilitating organized student arrival, dispersal, and campus access from Ramachandrapuram.',
  },
];

export const InfrastructurePage: React.FC = () => {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-10">
      {/* Page Header */}
      <div className="bg-gradient-to-br from-navy-950 via-navy-900 to-navy-800 text-white rounded-2xl p-7 sm:p-10 shadow-md border border-navy-800">
        <div className="space-y-3 max-w-3xl">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-500/15 text-amber-300 border border-amber-400/30">
            <Building2 className="h-3.5 w-3.5" />
            Campus &amp; Facilities
          </span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold tracking-tight">
            Campus Infrastructure &amp; Facilities
          </h1>
          <p className="text-slate-200 text-sm sm:text-base leading-relaxed">
            Explore the campus buildings, academic wings, open grounds, and entrance facilities at{' '}
            {SCHOOL_INFO.name} in {SCHOOL_INFO.location}.
          </p>
        </div>
      </div>

      {/* Campus Photo Showcase */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-7">
        {CAMPUS_FACILITIES.map((facility) => (
          <article
            key={facility.title}
            className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md hover:border-navy-200 transition-all flex flex-col"
          >
            <div className="aspect-[16/10] w-full bg-slate-100 overflow-hidden border-b border-slate-100">
              <img
                src={facility.photo.src}
                alt={facility.photo.alt}
                loading="lazy"
                className="w-full h-full object-cover hover:scale-[1.02] transition-transform duration-300"
              />
            </div>
            <div className="p-6 space-y-2 flex-1 flex flex-col justify-between">
              <div className="space-y-2">
                <p className="text-xs font-bold uppercase tracking-wider text-amber-700">
                  {facility.subtitle}
                </p>
                <h2 className="font-serif text-xl font-bold text-navy-950">{facility.title}</h2>
                <p className="text-sm text-slate-600 leading-relaxed">{facility.description}</p>
              </div>
            </div>
          </article>
        ))}
      </div>

      {/* Concise Neutral Administration Note */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-5">
        <div className="flex items-start gap-4 max-w-2xl">
          <div className="h-11 w-11 rounded-xl bg-navy-50 text-navy-800 flex items-center justify-center shrink-0 border border-navy-100">
            <Info className="h-5 w-5" />
          </div>
          <div className="space-y-1">
            <h2 className="font-serif text-lg font-bold text-navy-950">
              Additional Facility Information
            </h2>
            <p className="text-sm text-slate-600 leading-relaxed">
              Additional facility updates, campus notices, and infrastructure announcements are
              published directly by the school administration.
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <Link
            to="/gallery"
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-navy-900 text-sm font-semibold transition-colors"
          >
            View Campus Gallery
          </Link>
          <Link
            to="/contact"
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-navy-900 hover:bg-navy-800 text-white text-sm font-semibold transition-colors"
          >
            Contact Office
            <ArrowRight className="h-4 w-4 text-amber-300" />
          </Link>
        </div>
      </div>
    </div>
  );
};
