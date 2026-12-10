import React, { useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { Bell, ExternalLink, Mail, MapPin, Menu, ShieldCheck, X } from 'lucide-react';
import { SchoolEmblem } from '../components/common/SchoolEmblem';
import { SCHOOL_INFO } from '../constants/schoolInfo';

const PRIMARY_NAV_ITEMS = [
  { label: 'Home', to: '/' },
  { label: 'About Us', to: '/about' },
  { label: 'Academics', to: '/academics' },
  { label: 'Infrastructure', to: '/infrastructure' },
  { label: 'Faculty', to: '/faculty' },
  { label: 'Gallery', to: '/gallery' },
  { label: 'Achievements', to: '/achievements' },
];

const FOOTER_NAV_ITEMS = [
  ...PRIMARY_NAV_ITEMS,
  { label: 'Notice Board', to: '/notices' },
  { label: 'Contact Us', to: '/contact' },
];

export const PublicLayout: React.FC = () => {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-800">
      {/* Top Institutional Bar */}
      <div className="bg-navy-950 text-slate-200 text-xs border-b border-navy-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-2 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-x-5 gap-y-1">
            <span className="inline-flex items-center gap-1.5 text-slate-200">
              <MapPin className="h-3.5 w-3.5 text-amber-400 shrink-0" />
              <span>Ramachandrapuram, Ambur – 635808, Tamil Nadu</span>
            </span>
            <a
              href={`mailto:${SCHOOL_INFO.email}`}
              className="hidden sm:inline-flex items-center gap-1.5 text-slate-300 hover:text-amber-300 transition-colors"
            >
              <Mail className="h-3.5 w-3.5 text-amber-400 shrink-0" />
              <span>{SCHOOL_INFO.email}</span>
            </a>
          </div>
          <div className="flex items-center gap-4">
            <a
              href={SCHOOL_INFO.mapsDirectionsUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="hidden md:inline-flex items-center gap-1 text-amber-300 hover:text-amber-200 font-medium transition-colors"
            >
              <span>Directions</span>
              <ExternalLink className="h-3 w-3" />
            </a>
            <Link
              to="/admin/login"
              className="inline-flex items-center gap-1.5 text-slate-200 hover:text-amber-300 font-semibold transition-colors"
            >
              <ShieldCheck className="h-3.5 w-3.5 text-amber-400" />
              <span>Admin Portal</span>
            </Link>
          </div>
        </div>
      </div>

      {/* Main Navigation */}
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-2.5 flex items-center justify-between gap-3">
          <Link to="/" className="flex items-center gap-2.5 sm:gap-3 min-w-0 shrink-0">
            <SchoolEmblem className="h-10 w-10 sm:h-12 sm:w-12" />
            <div className="min-w-0">
              <p className="font-serif text-sm sm:text-base xl:text-lg font-bold text-navy-950 leading-tight truncate">
                {SCHOOL_INFO.shortName}
              </p>
              <p className="text-[10px] sm:text-[11px] font-semibold text-gold-700 tracking-wide uppercase truncate max-w-[185px] sm:max-w-[230px] xl:max-w-none">
                {SCHOOL_INFO.subtitle}
              </p>
            </div>
          </Link>

          <nav
            className="hidden lg:flex items-center gap-0.5 xl:gap-1"
            aria-label="Primary Navigation"
          >
            {PRIMARY_NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `px-2 xl:px-2.5 py-2 rounded-lg text-[13px] xl:text-sm font-medium whitespace-nowrap transition-colors ${
                    isActive
                      ? 'bg-navy-50 text-navy-950 font-semibold border-b-2 border-gold-500 rounded-b-none'
                      : 'text-slate-600 hover:text-navy-950 hover:bg-slate-100'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}

            <div className="flex items-center gap-2 ml-2 pl-2 border-l border-slate-200">
              <NavLink
                to="/notices"
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-[13px] xl:text-sm font-semibold whitespace-nowrap transition-colors ${
                    isActive
                      ? 'bg-navy-950 text-amber-300 shadow-sm'
                      : 'bg-navy-900 hover:bg-navy-800 text-white shadow-sm'
                  }`
                }
              >
                <Bell className="h-3.5 w-3.5 text-amber-300" />
                <span>Notice Board</span>
              </NavLink>
              <NavLink
                to="/contact"
                className={({ isActive }) =>
                  `inline-flex items-center px-3 py-2 rounded-lg text-[13px] xl:text-sm font-semibold whitespace-nowrap transition-colors border ${
                    isActive
                      ? 'bg-gold-600 text-white border-gold-600 shadow-sm'
                      : 'bg-gold-500 hover:bg-gold-600 text-white border-gold-500 shadow-sm'
                  }`
                }
              >
                Contact Us
              </NavLink>
            </div>
          </nav>

          <div className="flex items-center gap-1.5 shrink-0 lg:hidden">
            <Link
              to="/notices"
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-navy-900 text-white text-xs font-semibold"
            >
              <Bell className="h-3.5 w-3.5 text-amber-300" />
              <span>Notices</span>
            </Link>
            <button
              type="button"
              onClick={() => setMobileOpen((prev) => !prev)}
              className="p-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100"
              aria-label="Toggle navigation menu"
              aria-expanded={mobileOpen}
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Drawer */}
        {mobileOpen && (
          <nav
            className="lg:hidden border-t border-slate-200 bg-white px-4 py-3 space-y-1 shadow-md"
            aria-label="Mobile Navigation"
          >
            {PRIMARY_NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `block px-3 py-2.5 rounded-lg text-sm font-medium ${
                    isActive
                      ? 'bg-navy-50 text-navy-950 font-semibold border-l-4 border-gold-500'
                      : 'text-slate-700 hover:bg-slate-100'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
            <div className="pt-2 mt-2 border-t border-slate-100 grid grid-cols-2 gap-2">
              <NavLink
                to="/notices"
                onClick={() => setMobileOpen(false)}
                className="inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-lg bg-navy-900 text-white text-sm font-semibold"
              >
                <Bell className="h-4 w-4 text-amber-300" />
                <span>Notice Board</span>
              </NavLink>
              <NavLink
                to="/contact"
                onClick={() => setMobileOpen(false)}
                className="inline-flex items-center justify-center px-3 py-2.5 rounded-lg bg-gold-500 text-white text-sm font-semibold"
              >
                Contact Us
              </NavLink>
            </div>
          </nav>
        )}
      </header>

      {/* Page Body */}
      <main className="flex-1">
        <Outlet />
      </main>

      {/* Footer */}
      <footer className="bg-navy-950 text-slate-300 mt-16 border-t-4 border-gold-500">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 grid grid-cols-1 md:grid-cols-12 gap-8 lg:gap-10">
          <div className="md:col-span-5 space-y-4">
            <div className="flex items-center gap-3.5">
              <div className="bg-white rounded-xl p-1.5 shadow-sm shrink-0">
                <SchoolEmblem className="h-11 w-11" />
              </div>
              <div>
                <h3 className="font-serif text-base sm:text-lg font-bold text-white leading-snug">
                  {SCHOOL_INFO.name}
                </h3>
                <p className="text-xs font-medium text-amber-300 mt-0.5">
                  {SCHOOL_INFO.location}, India
                </p>
              </div>
            </div>
            <p className="text-sm text-slate-300/90 leading-relaxed max-w-md">
              Dedicated to disciplined, value-based matriculation and higher secondary education
              for students across Ambur and surrounding communities in Tirupattur District.
            </p>
          </div>

          <div className="md:col-span-3">
            <h4 className="text-xs font-semibold text-amber-300 uppercase tracking-wider mb-3.5">
              Quick Links
            </h4>
            <ul className="grid grid-cols-2 md:grid-cols-1 gap-x-4 gap-y-2 text-sm">
              {FOOTER_NAV_ITEMS.map((item) => (
                <li key={item.to}>
                  <Link
                    to={item.to}
                    className="text-slate-300 hover:text-amber-300 transition-colors"
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          <div className="md:col-span-4 space-y-3 text-sm">
            <h4 className="text-xs font-semibold text-amber-300 uppercase tracking-wider mb-3.5">
              School Address &amp; Contact
            </h4>
            <p className="flex items-start gap-2.5 text-slate-300 leading-relaxed">
              <MapPin className="h-4 w-4 text-amber-400 shrink-0 mt-1" />
              <span>{SCHOOL_INFO.address}</span>
            </p>
            <p className="flex items-center gap-2.5 text-slate-300">
              <Mail className="h-4 w-4 text-amber-400 shrink-0" />
              <a
                href={`mailto:${SCHOOL_INFO.email}`}
                className="hover:text-amber-300 transition-colors break-all"
              >
                {SCHOOL_INFO.email}
              </a>
            </p>
            <div className="pt-1">
              <a
                href={SCHOOL_INFO.mapsDirectionsUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-900 hover:bg-navy-800 border border-navy-700 text-amber-300 text-xs font-semibold transition-colors"
              >
                <MapPin className="h-3.5 w-3.5" />
                <span>Get Directions on Google Maps</span>
                <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </div>
        </div>

        <div className="border-t border-navy-900 bg-navy-950/90">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
            <p>
              &copy; {new Date().getFullYear()} {SCHOOL_INFO.name}. All rights reserved.
            </p>
            <p className="text-slate-400">Ambur, Tirupattur District, Tamil Nadu</p>
          </div>
        </div>
      </footer>
    </div>
  );
};
