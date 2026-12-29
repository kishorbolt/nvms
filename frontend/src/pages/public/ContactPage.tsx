import React, { useEffect, useState } from 'react';
import { Building2, ExternalLink, Mail, MapPin, Navigation } from 'lucide-react';
import { CAMPUS_PHOTOS, SCHOOL_INFO, isPlaceholderText } from '../../constants/schoolInfo';
import { noticeService } from '../../services/noticeService';
import { SchoolProfile } from '../../types/api';

export const ContactPage: React.FC = () => {
  const [profile, setProfile] = useState<SchoolProfile | null>(null);

  useEffect(() => {
    noticeService.getSchoolProfile().then(setProfile).catch(() => {});
  }, []);

  const schoolName =
    profile?.school_name && !isPlaceholderText(profile.school_name)
      ? profile.school_name
      : SCHOOL_INFO.name;

  const address =
    profile?.address && !isPlaceholderText(profile.address)
      ? profile.address
      : SCHOOL_INFO.address;

  const email =
    profile?.contact_email && !isPlaceholderText(profile.contact_email)
      ? profile.contact_email
      : SCHOOL_INFO.email;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-12">
      {/* Page Header */}
      <div className="bg-gradient-to-br from-ivory-100 via-white to-orange-50/60 text-slate-800 rounded-2xl p-7 sm:p-10 shadow-sm border border-amber-200/80">
        <div className="space-y-3 max-w-3xl">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-orange-50 text-orange-700 border border-orange-200">
            <MapPin className="h-3.5 w-3.5 text-orange-600" />
            Official School Office
          </span>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold tracking-tight text-navy-950">
            Contact Us
          </h1>
          <p className="text-slate-600 text-sm sm:text-base leading-relaxed">
            Reach out to {SCHOOL_INFO.name} for parent inquiries, admissions guidance, and official
            school correspondence.
          </p>
        </div>
      </div>

      {/* Verified Contact Details */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="h-11 w-11 rounded-xl bg-orange-50 text-orange-600 border border-orange-200/80 flex items-center justify-center">
            <Building2 className="h-5 w-5" />
          </div>
          <h2 className="text-xs font-bold uppercase tracking-wider text-orange-600">School</h2>
          <p className="font-serif text-base font-bold text-navy-950">{schoolName}</p>
          <p className="text-xs text-slate-500">{SCHOOL_INFO.subtitle}</p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="h-11 w-11 rounded-xl bg-orange-50 text-orange-600 border border-orange-200/80 flex items-center justify-center">
            <MapPin className="h-5 w-5" />
          </div>
          <h2 className="text-xs font-bold uppercase tracking-wider text-orange-600">
            Campus Address
          </h2>
          <p className="text-sm text-slate-700 leading-relaxed font-medium">{address}</p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="h-11 w-11 rounded-xl bg-orange-50 text-orange-600 border border-orange-200/80 flex items-center justify-center">
            <Mail className="h-5 w-5" />
          </div>
          <h2 className="text-xs font-bold uppercase tracking-wider text-orange-600">
            Official Email
          </h2>
          <a
            href={`mailto:${email}`}
            className="inline-block text-sm font-semibold text-navy-900 hover:text-orange-600 hover:underline break-all transition-colors"
          >
            {email}
          </a>
          <p className="text-xs text-slate-500">
            Direct email to the Principal &amp; Administration Office
          </p>
        </div>
      </div>

      {/* FIND OUR SCHOOL Section */}
      <section aria-labelledby="find-our-school-heading" className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div className="space-y-1">
            <p className="text-xs font-bold uppercase tracking-widest text-orange-600">
              FIND OUR SCHOOL
            </p>
            <h2
              id="find-our-school-heading"
              className="font-serif text-2xl sm:text-3xl font-bold text-navy-950"
            >
              Campus Location &amp; Directions
            </h2>
          </div>
          <a
            href={SCHOOL_INFO.mapsDirectionsUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-orange-600 hover:bg-orange-700 text-white font-bold text-sm shadow-sm transition-colors shrink-0"
          >
            <Navigation className="h-4 w-4" />
            Get Directions
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
          {/* Campus Entrance Card */}
          <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm flex flex-col">
            <div className="aspect-[16/10] w-full bg-slate-100 overflow-hidden border-b border-slate-100">
              <img
                src={CAMPUS_PHOTOS.entranceGate.src}
                alt={CAMPUS_PHOTOS.entranceGate.alt}
                loading="lazy"
                className="w-full h-full object-cover"
              />
            </div>
            <div className="p-6 flex-1 flex flex-col justify-between space-y-5">
              <div className="space-y-2">
                <p className="text-xs font-bold uppercase tracking-wider text-orange-600">
                  {CAMPUS_PHOTOS.entranceGate.title}
                </p>
                <h3 className="font-serif text-lg font-bold text-navy-950">{schoolName}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{address}</p>
              </div>
              <a
                href={SCHOOL_INFO.mapsDirectionsUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="w-full inline-flex items-center justify-center gap-2 px-4 py-3 rounded-xl bg-ivory-100 hover:bg-orange-50 border border-amber-200 hover:border-orange-300 text-navy-900 text-sm font-semibold transition-colors"
              >
                <Navigation className="h-4 w-4 text-orange-600" />
                Get Directions on Google Maps
                <ExternalLink className="h-3.5 w-3.5 text-orange-600" />
              </a>
            </div>
          </div>

          {/* Embedded Google Map */}
          <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm flex flex-col min-h-[340px]">
            <iframe
              src={SCHOOL_INFO.mapsEmbedUrl}
              title="V. Nalini Vidyalaya Matric Hr. Sec. School Campus Map"
              loading="lazy"
              referrerPolicy="no-referrer-when-downgrade"
              className="w-full flex-1 min-h-[340px] border-0"
              allowFullScreen
            />
          </div>
        </div>
      </section>
    </div>
  );
};
