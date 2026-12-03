import React from 'react';
import { useApp } from '../context/AppContext';
import { useNavigate, NavLink } from 'react-router-dom';
import { t } from '../i18n';
import {
  Activity, LogOut, ShieldCheck, History, Map, Home,
  User, RefreshCw, Image as ImageIcon, PhoneCall
} from 'lucide-react';

export default function Navbar() {
  const { user, lang, setLang, doLogout, doLoginDemo, isLoading } = useApp();
  const navigate = useNavigate();
  const isRtl = lang === 'ar';

  const handleSwitchRole = async () => {
    if (!user) return;
    const newRole = user.role === 'patient' ? 'admin' : 'patient';
    await doLoginDemo(newRole);
    navigate(newRole === 'admin' ? '/admin' : '/patient');
  };

  const navLinks = user?.role === 'admin'
    ? [
        { to: '/admin', label: lang === 'ar' ? 'لوحة الإدارة' : 'Admin Portal', icon: <ShieldCheck size={15} /> },
        { to: '/providers', label: lang === 'ar' ? 'دليل طنطا ومصر' : 'Providers Directory', icon: <Map size={15} /> },
        { to: '/images', label: lang === 'ar' ? 'الأشعة والروشتات' : 'Imaging & Rx', icon: <ImageIcon size={15} /> },
      ]
    : [
        { to: '/patient', label: lang === 'ar' ? 'فرز الأعراض' : 'Symptom Triage', icon: <Activity size={15} /> },
        { to: '/images', label: lang === 'ar' ? 'الأشعة والروشتات' : 'Imaging & Rx', icon: <ImageIcon size={15} /> },
        { to: '/providers', label: lang === 'ar' ? 'دليل الأطباء والمستشفيات' : 'Tanta Providers', icon: <Map size={15} /> },
        { to: '/patient/history', label: lang === 'ar' ? 'السجل' : 'History', icon: <History size={15} /> },
      ];

  return (
    <header
      className="navbar sticky top-0 z-50 backdrop-blur-md bg-white/90 border-b border-slate-200/90"
      dir={isRtl ? 'rtl' : 'ltr'}
    >
      <div className="max-w-7xl mx-auto h-14 px-4 flex items-center justify-between gap-3">
        {/* Brand */}
        <NavLink to="/" className="flex items-center gap-2.5 shrink-0 no-underline group">
          <div className="w-8 h-8 rounded-lg bg-teal-700 flex items-center justify-center text-white">
            <Activity size={17} strokeWidth={2.25} />
          </div>
          <div className="flex flex-col leading-tight">
            <span className="text-sm font-bold text-slate-900 tracking-tight whitespace-nowrap">
              {t(lang, 'appName')}
            </span>
            <span className="text-[11px] font-medium text-slate-500 hidden xl:block whitespace-nowrap">
              {lang === 'ar' ? 'منصة الفرز والتوجيه السريري' : 'Clinical Triage & Precision'}
            </span>
          </div>
        </NavLink>

        {/* Desktop Primary Clinical Nav Links */}
        <nav className="hidden lg:flex items-center gap-1 flex-1 min-w-0 px-2">
          {!user && (
            <NavLink
              to="/"
              className={({ isActive }) =>
                `inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-semibold whitespace-nowrap transition ${
                  isActive
                    ? 'bg-teal-50 text-teal-800 border border-teal-200/80'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`
              }
            >
              <Home size={14} />
              <span>{t(lang, 'nav_home')}</span>
            </NavLink>
          )}
          {navLinks.map(l => (
            <NavLink
              key={l.to}
              to={l.to}
              className={({ isActive }) =>
                `inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-semibold whitespace-nowrap transition ${
                  isActive
                    ? 'bg-teal-50 text-teal-800 border border-teal-200/80'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`
              }
            >
              {l.icon}
              <span>{l.label}</span>
            </NavLink>
          ))}
        </nav>

        {/* Right Utility Cluster */}
        <div className="flex items-center gap-2 shrink-0">
          {/* Persistent Compact Emergency Hotline Pill */}
          <div
            className="inline-flex items-center rounded-md border border-red-200/90 bg-red-50/70 px-2 py-1 text-[11px] font-mono tabular-nums gap-1.5 sm:gap-2"
            aria-label="Emergency Hotlines"
          >
            <a
              href="tel:123"
              className="inline-flex items-center gap-1 font-semibold text-red-700 hover:text-red-900"
              title={lang === 'ar' ? 'الإسعاف المصري 123' : 'Egypt Ambulance 123'}
            >
              <PhoneCall size={11} />
              <span>123</span>
            </a>
            <span className="text-red-300 hidden sm:inline">|</span>
            <a
              href="tel:16328"
              className="font-semibold text-slate-700 hover:text-slate-900 hidden sm:inline"
              title={lang === 'ar' ? 'خط الدعم النفسي والأزمات 16328' : 'Support Hotline 16328'}
            >
              16328
            </a>
          </div>

          {/* Role indicator + Portal quick toggle */}
          {user && (
            <span className="hidden lg:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[11.5px] font-semibold border border-slate-200 bg-slate-50 text-slate-700">
              {user.role === 'admin' ? <ShieldCheck size={13} className="text-teal-700" /> : <User size={13} className="text-teal-700" />}
              <span>{user.role === 'patient' ? t(lang, 'patient_role') : t(lang, 'admin_role')}</span>
            </span>
          )}

          {user?.is_demo && (
            <button
              type="button"
              className="hidden sm:inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[11.5px] font-semibold border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 transition cursor-pointer"
              onClick={handleSwitchRole}
              disabled={isLoading}
              title={t(lang, 'switchRole')}
            >
              <RefreshCw size={12} />
              <span className="hidden xl:inline">{lang === 'ar' ? 'تبديل البوابة' : 'Portal'}</span>
            </button>
          )}

          {/* Crisp AR | EN Segmented Toggle */}
          <div
            className="inline-flex items-center rounded-md border border-slate-200 bg-slate-100 p-0.5 font-mono text-[11px] font-semibold"
            role="group"
            aria-label="Language Switcher"
          >
            <button
              type="button"
              onClick={() => setLang('ar')}
              className={`px-2 py-0.5 rounded transition cursor-pointer ${
                lang === 'ar' ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              AR
            </button>
            <button
              type="button"
              onClick={() => setLang('en')}
              className={`px-2 py-0.5 rounded transition cursor-pointer ${
                lang === 'en' ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              EN
            </button>
          </div>

          {/* Logout */}
          {user && (
            <button
              type="button"
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-semibold border border-slate-200 bg-white hover:bg-red-50 hover:text-red-700 hover:border-red-200 text-slate-600 transition cursor-pointer"
              onClick={() => {
                doLogout();
                navigate('/');
              }}
              title={t(lang, 'nav_logout')}
            >
              <LogOut size={13} />
              <span className="hidden lg:inline">{t(lang, 'nav_logout')}</span>
            </button>
          )}
        </div>
      </div>

      {/* Clean Mobile & Tablet Secondary Navigation Strip (Zero Horizontal Scrollbar) */}
      <nav className="lg:hidden border-t border-slate-100 px-3 py-1.5 flex flex-wrap items-center gap-1 bg-slate-50/70">
        {!user && (
          <NavLink
            to="/"
            className={({ isActive }) =>
              `inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11.5px] font-semibold transition ${
                isActive ? 'bg-teal-50 text-teal-800 border border-teal-200/80' : 'text-slate-600 hover:bg-white'
              }`
            }
          >
            <Home size={12} />
            <span>{t(lang, 'nav_home')}</span>
          </NavLink>
        )}
        {navLinks.map(l => (
          <NavLink
            key={`mob-${l.to}`}
            to={l.to}
            className={({ isActive }) =>
              `inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11.5px] font-semibold transition ${
                isActive ? 'bg-teal-50 text-teal-800 border border-teal-200/80' : 'text-slate-600 hover:bg-white'
              }`
            }
          >
            {l.icon}
            <span>{l.label}</span>
          </NavLink>
        ))}
      </nav>
    </header>
  );
}
