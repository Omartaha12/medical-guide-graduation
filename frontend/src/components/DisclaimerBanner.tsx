import React from 'react';
import { useApp } from '../context/AppContext';
import { t } from '../i18n';
import { ShieldAlert, Phone } from 'lucide-react';

export default function DisclaimerBanner() {
  const { lang } = useApp();
  const isRtl = lang === 'ar';
  return (
    <footer className="disclaimer-banner" dir={isRtl ? 'rtl' : 'ltr'} role="alert">
      <div className="max-w-7xl mx-auto w-full flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <ShieldAlert size={14} className="disclaimer-icon" />
          <span className="disclaimer-text">{t(lang, 'disclaimer')}</span>
        </div>
        <div className="disclaimer-calls">
          <a href="tel:123" className="emergency-link">
            <Phone size={11} /> {t(lang, 'emergency_call')}
          </a>
          <a href="tel:16328" className="crisis-link">
            <Phone size={11} /> {t(lang, 'crisis_call')}
          </a>
        </div>
      </div>
    </footer>
  );
}
