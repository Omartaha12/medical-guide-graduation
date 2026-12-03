import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { t } from '../i18n';
import type { HealthcareProviderOut, ProviderSuggestionDTO } from '../types';
import { translateSpecialty, translateCity } from '../utils/clinicalTranslations';
import {
  MapPin, Phone, Navigation, ShieldCheck, Ambulance, Clock,
  Building2, Stethoscope, ChevronDown, ChevronUp, AlertTriangle,
  Star, Copy, Check, Car
} from 'lucide-react';

export function formatDoctorDisplay(title?: string, name?: string, lang: 'ar' | 'en' = 'ar'): string {
  if (!name) return '';
  const cleanTitle = (title || 'استشاري').trim();
  let cleanName = name.trim();

  const deptKeywords = ['مستشفى', 'مركز', 'قسم', 'عيادات', 'وحدة', 'طوارئ'];
  if (deptKeywords.some(k => cleanName.includes(k))) {
    return cleanName;
  }

  cleanName = cleanName.replace(/\s*—\s*(استشاري|أخصائي|أ\.د\.?.*)$/, '').trim();
  cleanName = cleanName.replace(/^أ\.د\.?\s*(د\.?\s*)?/, '').trim();
  cleanName = cleanName.replace(/^استشاري\s*(د\.?\s*)?/, '').trim();
  cleanName = cleanName.replace(/^أخصائي\s*(د\.?\s*)?/, '').trim();
  cleanName = cleanName.replace(/^د\.?\s*/, '').trim();

  if (lang === 'en') {
    if (cleanTitle.includes('أ.د') || cleanTitle.includes('أستاذ') || cleanTitle.toLowerCase().includes('prof')) {
      return `Prof. Dr. ${cleanName}`;
    }
    if (cleanTitle.includes('استشاري') || cleanTitle.toLowerCase().includes('consultant')) {
      return `Dr. ${cleanName} — Consultant`;
    }
    if (cleanTitle.includes('أخصائي') || cleanTitle.toLowerCase().includes('specialist')) {
      return `Dr. ${cleanName} — Specialist`;
    }
    return `Dr. ${cleanName}`;
  }

  if (cleanTitle.includes('أ.د') || cleanTitle.includes('أستاذ')) {
    return `أ.د. ${cleanName}`;
  }
  if (cleanTitle.includes('استشاري')) {
    return `د. ${cleanName} — استشاري`;
  }
  if (cleanTitle.includes('أخصائي')) {
    return `د. ${cleanName} — أخصائي`;
  }
  return cleanTitle ? `${cleanTitle} / د. ${cleanName}` : `د. ${cleanName}`;
}

interface Props {
  providers: (HealthcareProviderOut | ProviderSuggestionDTO)[];
  allowToggleShowAll?: boolean;
  initialLimit?: number;
}

export default function ProviderCards({
  providers,
  allowToggleShowAll = true,
  initialLimit = 3
}: Props) {
  const { lang } = useApp();
  const isRtl = lang === 'ar';
  const [showAll, setShowAll] = useState(false);
  const [copiedId, setCopiedId] = useState<number | null>(null);

  if (!providers.length) {
    return <p className="text-sm text-slate-500 py-4" dir={isRtl ? 'rtl' : 'ltr'}>{t(lang, 'no_providers')}</p>;
  }

  const visibleProviders = (allowToggleShowAll && !showAll && providers.length > initialLimit)
    ? providers.slice(0, initialLimit)
    : providers;

  const handleCopyPhone = (id: number, phone: string) => {
    if (navigator.clipboard && phone) {
      navigator.clipboard.writeText(phone).catch(() => {});
    }
    setCopiedId(id);
    setTimeout(() => setCopiedId(prev => (prev === id ? null : prev)), 1800);
  };

  return (
    <div className="provider-cards-container" dir={isRtl ? 'rtl' : 'ltr'}>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
        {visibleProviders.map(p => {
          const isSample = 'is_sample' in p ? p.is_sample : false;
          const estDrive = 'estimated_drive_minutes' in p ? p.estimated_drive_minutes : undefined;
          const cityTranslated = p.city ? translateCity(p.city, lang) : '';
          const cityStr = cityTranslated ? ` · ${cityTranslated}` : '';
          const isClinic = p.provider_type === 'private_clinic' || p.facility_type?.toLowerCase().includes('clinic');
          const doctorDisplay = formatDoctorDisplay(p.doctor_title, p.doctor_name, lang);
          const specialtyLabel = translateSpecialty(p.specialty, lang);

          return (
            <article
              key={p.id}
              className={`bg-white border border-slate-200/90 rounded-xl p-4 flex flex-col justify-between gap-3 transition hover:border-teal-600/60 ${
                p.is_emergency ? 'border-s-4 border-s-red-600' : ''
              }`}
            >
              <div className="space-y-2.5">
                {/* Top Metadata Strip */}
                <div className="flex items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    {isClinic ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-teal-50 text-teal-800 border border-teal-200/80">
                        <Stethoscope size={11} />
                        <span>{t(lang, 'private_clinic_badge')}</span>
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-slate-100 text-slate-800 border border-slate-200">
                        <Building2 size={11} />
                        <span>{t(lang, 'hospital_badge')}</span>
                      </span>
                    )}

                    {p.is_emergency && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-red-50 text-red-700 border border-red-200">
                        <Ambulance size={11} />
                        <span>{t(lang, 'emergency_badge')}</span>
                      </span>
                    )}

                    {p.source === 'live_osm' || p.source === 'osm_live' ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-sky-50 text-sky-800 border border-sky-200">
                        <Navigation size={11} />
                        <span>{isRtl ? 'بيانات خرائط حية' : 'Live Map Data'}</span>
                      </span>
                    ) : isSample ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                        <AlertTriangle size={11} />
                        <span>{isRtl ? 'غير مؤكد' : 'Sample / Unverified'}</span>
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                        <ShieldCheck size={11} />
                        <span>
                          {p.source === 'tabibak_delta_directory'
                            ? (isRtl ? 'دليل أطباء الدلتا' : 'Delta Directory')
                            : p.source === 'local_verified_tanta'
                            ? (isRtl ? 'دليل طنطا المحلي' : 'Local Tanta Directory')
                            : t(lang, 'verified_badge')}
                        </span>
                      </span>
                    )}

                    {p.fees !== undefined && p.fees !== null && p.fees > 0 ? (
                      <span
                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold font-mono tabular-nums bg-teal-50 text-teal-900 border border-teal-200"
                        data-testid="provider-fee-badge"
                      >
                        {isRtl ? `الكشف: ${p.fees} ج.م` : `Fee: ${p.fees} EGP`}
                      </span>
                    ) : p.source === 'tabibak_delta_directory' ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-slate-100 text-slate-600 border border-slate-200">
                        {isRtl ? 'الكشف: غير محدد' : 'Fee: Unspecified'}
                      </span>
                    ) : null}
                  </div>

                  <span className="inline-flex items-center gap-1 font-mono tabular-nums text-xs font-semibold text-slate-700 shrink-0">
                    <Star size={12} className="text-amber-500 fill-amber-500" />
                    <span>{p.rating ? p.rating.toFixed(1) : '4.8'}</span>
                  </span>
                </div>

                {/* Title & Specialty */}
                <div>
                  <h3 className="text-sm font-bold text-slate-900 leading-snug">
                    {p.facility_name}
                  </h3>
                  <p className="text-xs font-semibold text-teal-700 mt-0.5">
                    {specialtyLabel}
                  </p>
                  {doctorDisplay && (
                    <p className="text-xs text-slate-600 mt-1 font-medium">
                      {doctorDisplay}
                    </p>
                  )}

                  {p.sub_specialty_tags && (
                    <div className="flex flex-wrap gap-1 mt-1.5">
                      {p.sub_specialty_tags
                        .split(/[،,]/)
                        .map(s => s.trim())
                        .filter(Boolean)
                        .slice(0, 3)
                        .map((tag, idx) => (
                          <span
                            key={idx}
                            className="inline-block px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200/70 text-[10.5px] font-medium"
                          >
                            {tag}
                          </span>
                        ))}
                    </div>
                  )}

                  {p.reviews_highlights && (
                    <p className="text-[11px] text-slate-500 mt-1.5 leading-relaxed line-clamp-2 bg-slate-50/80 px-2 py-1 rounded border border-slate-100">
                      {p.reviews_highlights}
                    </p>
                  )}
                </div>

                {/* Address & Hours */}
                <div className="space-y-1.5 text-xs text-slate-600 pt-1 border-t border-slate-100">
                  <div className="flex items-start gap-1.5">
                    <MapPin size={13} className="text-slate-400 mt-0.5 shrink-0" />
                    <span className="leading-snug">{p.address}{cityStr}</span>
                  </div>

                  {p.availability_timeframe && (
                    <div className="flex items-start gap-1.5 bg-slate-50 px-2.5 py-1.5 rounded-md border border-slate-200/70 text-slate-700">
                      <Clock size={12} className="text-teal-700 mt-0.5 shrink-0" />
                      <span className="leading-snug">{p.availability_timeframe}</span>
                    </div>
                  )}
                </div>
              </div>

              {/* Bottom Telemetry & Actions */}
              <div className="space-y-2 pt-2 border-t border-slate-100">
                {p.distance_km !== undefined && p.distance_km !== null && (
                  <div className="flex items-center justify-between text-[11.5px] font-mono tabular-nums text-slate-700 bg-slate-50 px-2.5 py-1 rounded border border-slate-200/60">
                    <span className="inline-flex items-center gap-1 font-semibold text-teal-800">
                      <MapPin size={11} />
                      <span>{p.distance_km.toFixed(1)} km</span>
                    </span>
                    {estDrive !== undefined && (
                      <span className="inline-flex items-center gap-1 text-slate-500">
                        <Car size={11} />
                        <span>~{estDrive} min</span>
                      </span>
                    )}
                  </div>
                )}

                <div className="flex items-center gap-1.5">
                  {p.phone && p.phone.trim() ? (
                    <a
                      href={`tel:${p.phone}`}
                      className="flex-1 inline-flex items-center justify-center gap-1.5 py-1.5 px-2.5 bg-teal-700 hover:bg-teal-800 text-white rounded-md text-xs font-semibold transition"
                    >
                      <Phone size={12} />
                      <span className="font-mono tabular-nums" dir="ltr">{p.phone}</span>
                    </a>
                  ) : (
                    <a
                      href={p.google_maps_url || p.google_maps_directions_url || `https://www.google.com/maps/search/?api=1&query=${p.latitude},${p.longitude}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex-1 inline-flex items-center justify-center gap-1.5 py-1.5 px-2.5 bg-teal-700 hover:bg-teal-800 text-white rounded-md text-xs font-semibold transition"
                    >
                      <MapPin size={12} />
                      <span>{isRtl ? 'عرض على الخريطة' : 'View on Google Maps'}</span>
                    </a>
                  )}

                  {p.phone && p.phone.trim() && (
                    <button
                      type="button"
                      onClick={() => handleCopyPhone(p.id, p.phone)}
                      className="inline-flex items-center justify-center p-1.5 bg-white hover:bg-slate-100 text-slate-600 border border-slate-200 rounded-md transition cursor-pointer"
                      title={lang === 'ar' ? 'نسخ الرقم' : 'Copy phone'}
                      aria-label={lang === 'ar' ? 'نسخ رقم الهاتف' : 'Copy phone number'}
                    >
                      {copiedId === p.id ? <Check size={13} className="text-emerald-600" /> : <Copy size={13} />}
                    </button>
                  )}

                  {(p.google_maps_directions_url || p.google_maps_url) && (
                    <a
                      href={p.google_maps_directions_url || p.google_maps_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center justify-center gap-1 py-1.5 px-2.5 bg-slate-100 hover:bg-slate-200 text-slate-800 border border-slate-200 rounded-md text-xs font-semibold transition"
                      title={t(lang, 'view_location')}
                    >
                      <Navigation size={12} className="text-slate-600" />
                      <span>{lang === 'ar' ? 'خريطة' : 'Maps'}</span>
                    </a>
                  )}
                </div>
              </div>
            </article>
          );
        })}
      </div>

      {allowToggleShowAll && providers.length > initialLimit && (
        <div className="flex justify-center mt-4">
          <button
            type="button"
            onClick={() => setShowAll(!showAll)}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-md border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold transition cursor-pointer"
          >
            {showAll ? (
              <>
                <ChevronUp size={14} className="text-teal-700" />
                <span>{lang === 'ar' ? 'عرض أقل (أفضل 3 ترشيحات فقط)' : 'Show Less (Top 3 Only)'}</span>
              </>
            ) : (
              <>
                <ChevronDown size={14} className="text-teal-700" />
                <span>
                  {lang === 'ar' ? `عرض جميع النتائج (${providers.length})` : `Show All Providers (${providers.length})`}
                </span>
              </>
            )}
          </button>
        </div>
      )}
    </div>
  );
}
