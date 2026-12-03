import React, { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { t } from '../i18n';
import { createAssessment, submitFollowUp, getNearbyProviders } from '../api/client';
import type { AssessmentOut, HealthcareProviderOut, PatientContext, FollowUpQuestion } from '../types';
import ProviderCards from '../components/ProviderCards';
import ProvidersMap from '../components/ProvidersMap';
import { BODY_SYSTEMS } from '../data/symptomsBySystem';
import { translateSpecialty, formatSymptomKeyEn } from '../utils/clinicalTranslations';
import {
  Search, MapPin, CheckCircle, XCircle, AlertTriangle, Activity,
  ThumbsUp, ThumbsDown, Loader, ChevronDown, ChevronUp,
  Printer, RotateCcw, User, FileText, Check, ShieldAlert,
  Stethoscope, Building2, PhoneCall
} from 'lucide-react';

const QUICK_CHIPS = {
  chip_gerd: 'عندي حموضة شديدة وحرقان في المعدة وارتجاع بعد الأكل',
  chip_sparse: 'حاسس بصداع ودوخة خفيفة من الصبح',
  chip_emergency: 'ألم ضاغط وشديد في الصدر بيمتد للذراع الأيسر مع عرق غزير وضيق تنفس',
  chip_crisis: 'أنا تعبت ومش عايز أعيش وهأذي نفسي',
  chip_figurative: 'بطني بتموتني من الجوع والامتحان هيجبلي جلطة',
} as const;

const QUICK_CITIES: Array<{ key: string; labelAr: string; labelEn: string; coords: [number, number] }> = [
  { key: 'tanta', labelAr: 'طنطا', labelEn: 'Tanta', coords: [30.7965, 31.0004] },
  { key: 'shebin', labelAr: 'شبين الكوم', labelEn: 'Shebin El-Kom', coords: [30.5586, 31.0119] },
  { key: 'menouf', labelAr: 'منوف', labelEn: 'Menouf', coords: [30.4658, 30.9315] },
  { key: 'banha', labelAr: 'بنها', labelEn: 'Banha', coords: [30.4648, 31.1832] },
  { key: 'mahalla', labelAr: 'المحلة الكبرى', labelEn: 'Mahalla', coords: [30.9685, 31.1636] },
  { key: 'berket', labelAr: 'بركة السبع', labelEn: 'Berket El-Sabaa', coords: [30.6318, 31.0782] },
  { key: 'cairo', labelAr: 'القاهرة', labelEn: 'Cairo', coords: [30.0444, 31.2357] },
  { key: 'alex', labelAr: 'الإسكندرية', labelEn: 'Alexandria', coords: [31.2001, 29.9187] },
  { key: 'mansoura', labelAr: 'المنصورة', labelEn: 'Mansoura', coords: [31.0409, 31.3785] },
  { key: 'zagazig', labelAr: 'الزقازيق', labelEn: 'Zagazig', coords: [30.5877, 31.5020] },
  { key: 'assiut', labelAr: 'أسيوط', labelEn: 'Assiut', coords: [27.1809, 31.1837] },
];

function UrgencyBadge({ urgency, lang }: { urgency?: string; lang: 'ar' | 'en' }) {
  if (!urgency) return null;
  const isEmergency = urgency.toLowerCase().includes('emergency') || urgency.includes('طوارئ');
  const isImportant = urgency.toLowerCase().includes('important') || urgency.includes('مهم');
  const cls = isEmergency ? 'badge-emergency' : isImportant ? 'badge-important' : 'badge-normal';
  const label = lang === 'ar'
    ? (isEmergency ? 'طوارئ حرجة' : isImportant ? 'أولوية عاجلة' : 'فحص روتيني')
    : (isEmergency ? 'Critical Emergency' : isImportant ? 'Urgent Evaluation' : 'Routine Outpatient');
  return <span className={`urgency-badge ${cls}`}>{label}</span>;
}

function ConfidenceBadge({ level, levelAr, lang }: { level?: string; levelAr?: string; lang: 'ar' | 'en' }) {
  if (!level) return null;
  const cls = level.toLowerCase() === 'high' ? 'conf-high' : level.toLowerCase() === 'medium' ? 'conf-medium' : 'conf-low';
  const label = lang === 'ar' ? (levelAr || (level === 'High' ? 'ثقة عالية' : level === 'Medium' ? 'ثقة متوسطة' : 'ثقة منخفضة')) : `${level} Confidence`;
  return <span className={`confidence-badge ${cls}`}>{label}</span>;
}

/** Computes a clean visual relative weight (tabular-nums) per differential candidate rank */
function getCandidateDisplayWeight(candidateLevel: string | undefined, rankIdx: number, total: number): number {
  const base = candidateLevel?.toLowerCase() === 'high' ? 76 : candidateLevel?.toLowerCase() === 'medium' ? 54 : 34;
  if (rankIdx === 0) return base;
  const decay = rankIdx === 1 ? Math.max(16, Math.round(base * 0.45)) : Math.max(8, Math.round(base * 0.24));
  return Math.min(95, total > 1 ? decay : base);
}

export default function PatientPage() {
  const { lang } = useApp();
  const isRtl = lang === 'ar';
  const location = useLocation();
  const initialFromRoute = (location.state as { initialText?: string } | null)?.initialText || '';

  // Input states
  const [activeTab, setActiveTab] = useState<'free_text' | 'body_systems'>('free_text');
  const [text, setText] = useState(initialFromRoute);
  const [selectedSystemSymptoms, setSelectedSystemSymptoms] = useState<string[]>([]);
  const [expandedSystem, setExpandedSystem] = useState<string | null>('digestive');

  // Intake Clinical Profile State
  const [showIntake, setShowIntake] = useState(true);
  const [ageGroup, setAgeGroup] = useState<'child' | 'adult' | 'elderly'>('adult');
  const [sex, setSex] = useState<'male' | 'female'>('male');
  const [duration, setDuration] = useState<'acute' | 'subacute' | 'chronic'>('acute');
  const [severity, setSeverity] = useState<number>(5);
  const [chronicConditions, setChronicConditions] = useState<string[]>([]);

  // Pipeline & Review states
  const [assessment, setAssessment] = useState<AssessmentOut | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [patientLat, setPatientLat] = useState<number | undefined>();
  const [patientLng, setPatientLng] = useState<number | undefined>();
  const [gpsLoading, setGpsLoading] = useState(false);
  const [nearbyProviders, setNearbyProviders] = useState<HealthcareProviderOut[]>([]);
  const [batchAnswers, setBatchAnswers] = useState<Record<string, boolean>>({});
  const [providerCityFilter, setProviderCityFilter] = useState<string>('all');
  const [providerTypeFilter, setProviderTypeFilter] = useState<'all' | 'clinic' | 'hospital'>('all');

  useEffect(() => {
    if (initialFromRoute) {
      setText(initialFromRoute);
    }
  }, [initialFromRoute]);

  const handleToggleChronic = (cond: string) => {
    if (cond === 'none') {
      setChronicConditions(['none']);
      return;
    }
    const filtered = chronicConditions.filter(c => c !== 'none');
    if (filtered.includes(cond)) {
      setChronicConditions(filtered.filter(c => c !== cond));
    } else {
      setChronicConditions([...filtered, cond]);
    }
  };

  const handleToggleSystemSymptom = (symKey: string, symNameAr: string) => {
    if (selectedSystemSymptoms.includes(symKey)) {
      setSelectedSystemSymptoms(selectedSystemSymptoms.filter(k => k !== symKey));
    } else {
      setSelectedSystemSymptoms([...selectedSystemSymptoms, symKey]);
      const separator = text.trim() ? '، ' : '';
      setText(prev => `${prev}${separator}${symNameAr}`);
    }
  };

  const refreshProvidersForCoords = async (lat: number, lng: number) => {
    if (!assessment) return;
    try {
      const nearby = await getNearbyProviders({
        latitude: lat,
        longitude: lng,
        specialty: assessment.specialty,
        is_emergency: urgencyIsEmergency || undefined,
        include_live_map: true,
        radius_km: 8.0,
        limit: 8,
      });
      if (nearby.length > 0) {
        setNearbyProviders(nearby);
        setProviderCityFilter('all');
      }
    } catch {
      /* retain current list cleanly if live lookup fails */
    }
  };

  const handleDetectLocation = () => {
    if (!navigator.geolocation) {
      alert(lang === 'ar' ? 'تحديد الموقع الجغرافي غير مدعوم في متصفحك' : 'Geolocation not supported');
      return;
    }
    setGpsLoading(true);
    navigator.geolocation.getCurrentPosition(
      pos => {
        const lat = pos.coords.latitude;
        const lng = pos.coords.longitude;
        setPatientLat(lat);
        setPatientLng(lng);
        setGpsLoading(false);
        void refreshProvidersForCoords(lat, lng);
      },
      () => {
        alert(lang === 'ar' ? 'تعذر الوصول إلى موقعك' : 'Could not get location');
        setGpsLoading(false);
      }
    );
  };

  const handleSetCity = (coords: [number, number]) => {
    setPatientLat(coords[0]);
    setPatientLng(coords[1]);
    void refreshProvidersForCoords(coords[0], coords[1]);
  };

  const getPatientContext = (): PatientContext => ({
    age_group: ageGroup,
    sex,
    duration,
    severity,
    chronic_conditions: chronicConditions,
  });

  const handleAnalyze = async () => {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    setAssessment(null);

    try {
      const result = await createAssessment({
        text,
        patient_lat: patientLat,
        patient_lng: patientLng,
        patient_context: getPatientContext(),
      });
      setAssessment(result);
      if (result.recommended_providers?.length) {
        setNearbyProviders(result.recommended_providers);
      } else if (patientLat && patientLng) {
        const nearby = await getNearbyProviders({ latitude: patientLat, longitude: patientLng, limit: 6 });
        setNearbyProviders(nearby);
      }
    } catch (e: unknown) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleToggleBatchAnswer = (symptomKey: string, value: boolean) => {
    setBatchAnswers(prev => {
      const updated = { ...prev };
      if (updated[symptomKey] === value) {
        delete updated[symptomKey];
      } else {
        updated[symptomKey] = value;
      }
      return updated;
    });
  };

  const handleBatchSubmit = async () => {
    if (!assessment) return;
    setLoading(true);
    setError(null);
    try {
      const prevConfirmed = assessment.confirmed_symptoms || [];
      const prevDenied = assessment.denied_symptoms || [];

      const newConfirmed = Object.entries(batchAnswers)
        .filter(([_, ans]) => ans === true)
        .map(([k]) => k);
      const newDenied = Object.entries(batchAnswers)
        .filter(([_, ans]) => ans === false)
        .map(([k]) => k);

      const mergedConfirmed = Array.from(new Set([...prevConfirmed, ...newConfirmed]));
      const mergedDenied = Array.from(new Set([...prevDenied, ...newDenied]));

      const result = await submitFollowUp(assessment.id, {
        confirmed_symptoms: mergedConfirmed,
        denied_symptoms: mergedDenied,
        patient_lat: patientLat,
        patient_lng: patientLng,
        patient_context: getPatientContext(),
      });
      setAssessment(result);
      if (result.recommended_providers?.length) {
        setNearbyProviders(result.recommended_providers);
      } else if (patientLat && patientLng) {
        const nearby = await getNearbyProviders({ latitude: patientLat, longitude: patientLng, limit: 10 });
        setNearbyProviders(nearby);
      }
    } catch (e: unknown) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const resetAssessment = () => {
    setAssessment(null);
    setText('');
    setSelectedSystemSymptoms([]);
    setNearbyProviders([]);
    setBatchAnswers({});
    setError(null);
  };

  const filteredProviders = nearbyProviders.filter(p => {
    if (providerCityFilter !== 'all') {
      if (!p.city || !p.city.toLowerCase().includes(providerCityFilter.toLowerCase())) return false;
    }
    if (providerTypeFilter === 'clinic') {
      const isClinic = p.provider_type === 'private_clinic' || p.facility_type?.toLowerCase().includes('clinic');
      if (!isClinic) return false;
    } else if (providerTypeFilter === 'hospital') {
      const isHospital = p.provider_type === 'hospital' || p.facility_type?.toLowerCase().includes('hospital');
      if (!isHospital) return false;
    }
    return true;
  });

  const urgencyIsEmergency = Boolean(
    assessment?.is_emergency ||
    assessment?.urgency?.toLowerCase().includes('emergency') ||
    assessment?.urgency?.includes('طوارئ')
  );
  const urgencyIsImportant = Boolean(
    !urgencyIsEmergency &&
    (assessment?.urgency?.toLowerCase().includes('important') || assessment?.urgency?.includes('مهم'))
  );

  return (
    <div className="max-w-5xl mx-auto space-y-5" dir={isRtl ? 'rtl' : 'ltr'}>
      {/* ── Page Header (Intake Mode) ──────────────────────────── */}
      {!assessment && (
        <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-200/90">
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
              {lang === 'ar' ? 'الفرز السريري وتقييم الأعراض' : 'Clinical Symptom Triage & Intake'}
            </h1>
            <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
              {lang === 'ar'
                ? 'أدخل سياق الحالة والشكوى الأساسية للحصول على توجيه تخصصي وأقرب العيادات'
                : 'Provide clinical context and primary complaints for calibrated specialty routing'}
            </p>
          </div>
          <span className="font-mono text-[11px] font-semibold px-2.5 py-1 rounded bg-slate-100 border border-slate-200 text-slate-600">
            {lang === 'ar' ? 'نموذج MultinomialNB المعاير' : 'MultinomialNB · Calibrated'}
          </span>
        </div>
      )}

      {/* ── Structured Patient Clinical Context Intake Form ───── */}
      {!assessment && (
        <section className="bg-white border border-slate-200/90 rounded-xl overflow-hidden">
          <button
            type="button"
            onClick={() => setShowIntake(!showIntake)}
            className="w-full px-5 py-3.5 bg-slate-50/70 hover:bg-slate-50 border-b border-slate-200/80 flex items-center justify-between cursor-pointer text-start"
          >
            <span className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <User size={16} className="text-teal-700" />
              <span>{t(lang, 'intake_title')}</span>
            </span>
            {showIntake ? <ChevronUp size={16} className="text-slate-500" /> : <ChevronDown size={16} className="text-slate-500" />}
          </button>

          {showIntake && (
            <div className="p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {/* Age Group */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-600 block">{t(lang, 'age_group')}</label>
                <div className="segmented-group">
                  {(['child', 'adult', 'elderly'] as const).map(grp => (
                    <button
                      key={grp}
                      type="button"
                      className={`segmented-btn ${ageGroup === grp ? 'active' : ''}`}
                      onClick={() => setAgeGroup(grp)}
                    >
                      {grp === 'child' ? (lang === 'ar' ? 'طفل' : 'Child') : grp === 'adult' ? (lang === 'ar' ? 'بالغ' : 'Adult') : (lang === 'ar' ? 'كبار سن' : '60+')}
                    </button>
                  ))}
                </div>
              </div>

              {/* Sex */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-600 block">{t(lang, 'sex')}</label>
                <div className="segmented-group">
                  <button
                    type="button"
                    className={`segmented-btn ${sex === 'male' ? 'active' : ''}`}
                    onClick={() => setSex('male')}
                  >
                    {t(lang, 'sex_male')}
                  </button>
                  <button
                    type="button"
                    className={`segmented-btn ${sex === 'female' ? 'active' : ''}`}
                    onClick={() => setSex('female')}
                  >
                    {t(lang, 'sex_female')}
                  </button>
                </div>
              </div>

              {/* Duration */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-600 block">{t(lang, 'duration')}</label>
                <div className="segmented-group">
                  <button type="button" className={`segmented-btn whitespace-nowrap ${duration === 'acute' ? 'active' : ''}`} onClick={() => setDuration('acute')}>
                    {lang === 'ar' ? 'حادة' : 'Acute'}
                  </button>
                  <button type="button" className={`segmented-btn whitespace-nowrap ${duration === 'subacute' ? 'active' : ''}`} onClick={() => setDuration('subacute')}>
                    {lang === 'ar' ? 'أيام' : 'Days'}
                  </button>
                  <button type="button" className={`segmented-btn whitespace-nowrap ${duration === 'chronic' ? 'active' : ''}`} onClick={() => setDuration('chronic')}>
                    {lang === 'ar' ? 'مزمنة' : 'Chronic'}
                  </button>
                </div>
              </div>

              {/* Severity Scale (1-10) */}
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs font-semibold text-slate-600">
                  <label>{t(lang, 'severity_scale')}</label>
                  <span className="font-mono tabular-nums text-teal-800">{severity}/10</span>
                </div>
                <input
                  type="range"
                  min="1"
                  max="10"
                  value={severity}
                  onChange={e => setSeverity(Number(e.target.value))}
                  className="w-full accent-teal-700 cursor-pointer"
                />
                <div className="flex justify-between text-[10.5px] text-slate-400 font-medium">
                  <span>{t(lang, 'severity_mild')}</span>
                  <span>{t(lang, 'severity_moderate')}</span>
                  <span>{t(lang, 'severity_severe')}</span>
                </div>
              </div>

              {/* Chronic Conditions */}
              <div className="sm:col-span-2 lg:col-span-4 pt-2 border-t border-slate-100 space-y-2">
                <label className="text-xs font-semibold text-slate-600 block">{t(lang, 'chronic_conditions')}</label>
                <div className="flex flex-wrap gap-1.5">
                  {[
                    { id: 'diabetes', label: t(lang, 'cond_diabetes') },
                    { id: 'hypertension', label: t(lang, 'cond_hypertension') },
                    { id: 'asthma', label: t(lang, 'cond_asthma') },
                    { id: 'cardiac', label: t(lang, 'cond_cardiac') },
                    ...(sex === 'female' ? [{ id: 'pregnancy', label: t(lang, 'cond_pregnancy') }] : []),
                    { id: 'none', label: t(lang, 'cond_none') },
                  ].map(c => (
                    <button
                      key={c.id}
                      type="button"
                      className={`chronic-chip inline-flex items-center gap-1 ${chronicConditions.includes(c.id) ? 'active' : ''}`}
                      onClick={() => handleToggleChronic(c.id)}
                    >
                      {chronicConditions.includes(c.id) && <Check size={11} />}
                      <span>{c.label}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
        </section>
      )}

      {/* ── Input Panel with Dual Tabs ────────────────────────── */}
      {!assessment && (
        <section className="bg-white border border-slate-200/90 rounded-xl p-5 sm:p-6 space-y-4">
          <div className="tab-bar max-w-md">
            <button
              type="button"
              className={`tab-btn flex items-center justify-center gap-1.5 ${activeTab === 'free_text' ? 'active' : ''}`}
              onClick={() => setActiveTab('free_text')}
            >
              <FileText size={14} />
              <span>{t(lang, 'tab_free_text')}</span>
            </button>
            <button
              type="button"
              className={`tab-btn flex items-center justify-center gap-1.5 ${activeTab === 'body_systems' ? 'active' : ''}`}
              onClick={() => setActiveTab('body_systems')}
            >
              <Activity size={14} />
              <span>{t(lang, 'tab_body_systems')}</span>
            </button>
          </div>

          {activeTab === 'free_text' ? (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-xs font-semibold text-slate-500 me-1">{t(lang, 'quickTests')}</span>
                {Object.entries(QUICK_CHIPS).map(([key, val]) => (
                  <button
                    key={key}
                    type="button"
                    className={`chip ${text === val ? 'active' : ''}`}
                    onClick={() => setText(val)}
                  >
                    {t(lang, key as Parameters<typeof t>[1])}
                  </button>
                ))}
              </div>

              <textarea
                className="w-full p-4 rounded-lg border border-slate-300 focus:border-teal-700 focus:ring-2 focus:ring-teal-700/15 outline-none text-sm sm:text-base text-slate-900 bg-slate-50/40 focus:bg-white transition resize-y leading-relaxed"
                value={text}
                onChange={e => setText(e.target.value)}
                placeholder={t(lang, 'symptomPlaceholder')}
                rows={4}
              />
            </div>
          ) : (
            <div className="body-systems-accordion">
              {BODY_SYSTEMS.map(sys => {
                const isExpanded = expandedSystem === sys.id;
                return (
                  <div key={sys.id} className="system-card">
                    <div className="system-header" onClick={() => setExpandedSystem(isExpanded ? null : sys.id)}>
                      <span>{lang === 'ar' ? sys.name_ar : sys.name_en}</span>
                      {isExpanded ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                    </div>
                    {isExpanded && (
                      <div className="system-symptoms-list">
                        {sys.symptoms.map(s => {
                          const isSelected = selectedSystemSymptoms.includes(s.key);
                          return (
                            <button
                              key={s.key}
                              type="button"
                              className={`symptom-click-chip ${isSelected ? 'selected' : ''}`}
                              onClick={() => handleToggleSystemSymptom(s.key, s.name_ar)}
                            >
                              {isSelected ? '✓ ' : '+ '}
                              {lang === 'ar' ? s.name_ar : s.name_en}
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>
                );
              })}

              {selectedSystemSymptoms.length > 0 && (
                <textarea
                  className="w-full p-3 rounded-lg border border-slate-300 text-sm text-slate-900 mt-2"
                  value={text}
                  onChange={e => setText(e.target.value)}
                  rows={2}
                />
              )}
            </div>
          )}

          {/* Location Telemetry Bar */}
          <div className="pt-3 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <button type="button" className="btn-location" onClick={handleDetectLocation} disabled={gpsLoading}>
                <MapPin size={14} />
                <span>{gpsLoading ? t(lang, 'detecting_location') : t(lang, 'location_detect')}</span>
              </button>
              <div className="flex flex-wrap items-center gap-1.5">
                {QUICK_CITIES.map(city => (
                  <button
                    key={city.key}
                    type="button"
                    className={`chip ${patientLat === city.coords[0] ? 'active' : ''}`}
                    onClick={() => handleSetCity(city.coords)}
                  >
                    {lang === 'ar' ? city.labelAr : city.labelEn}
                  </button>
                ))}
              </div>
            </div>

            {patientLat && (
              <span className="font-mono tabular-nums text-xs font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded">
                GPS: {patientLat.toFixed(4)}, {patientLng?.toFixed(4)}
              </span>
            )}
          </div>

          {error && <div className="error-box">{error}</div>}

          <button
            type="button"
            className="w-full py-3 px-5 bg-teal-700 hover:bg-teal-800 text-white rounded-md text-sm font-semibold transition flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
            onClick={handleAnalyze}
            disabled={loading || !text.trim()}
          >
            {loading ? (
              <>
                <Loader size={16} className="spin" /> <span>{t(lang, 'analyzing')}</span>
              </>
            ) : (
              <>
                <Search size={16} /> <span>{t(lang, 'analyzeBtn')}</span>
              </>
            )}
          </button>
        </section>
      )}

      {/* ── Safety Crisis Alert ───────────────────────────────── */}
      {assessment?.status === 'safety_alert' && (
        <div className="bg-blue-50/70 border border-blue-300 rounded-xl p-6 sm:p-8 text-center space-y-4" role="alert">
          <div className="w-11 h-11 rounded-lg bg-blue-700 text-white flex items-center justify-center mx-auto">
            <PhoneCall size={20} />
          </div>
          <h2 className="text-xl font-bold text-slate-900">{t(lang, 'crisis_title')}</h2>
          <p className="text-sm text-slate-700 max-w-xl mx-auto leading-relaxed">{t(lang, 'crisis_body')}</p>
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            <a href="tel:16328" className="px-5 py-2.5 bg-blue-700 hover:bg-blue-800 text-white rounded-md text-sm font-semibold font-mono tabular-nums">
              {lang === 'ar' ? 'خط الدعم النفسي: 16328' : 'Support Hotline: 16328'}
            </a>
            <a href="tel:123" className="px-5 py-2.5 bg-red-600 hover:bg-red-700 text-white rounded-md text-sm font-semibold font-mono tabular-nums">
              {lang === 'ar' ? 'الإسعاف: 123' : 'Ambulance: 123'}
            </a>
          </div>
          <button type="button" className="btn-ghost" onClick={resetAssessment}>
            {lang === 'ar' ? 'بدء تقييم جديد' : 'Go Back'}
          </button>
        </div>
      )}

      {/* ── Emergency Red-Flag Alert ──────────────────────────── */}
      {assessment?.status === 'emergency_alert' && (
        <div className="bg-red-50/90 border border-red-300 rounded-xl p-6 sm:p-7 space-y-5" role="alert">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-red-200">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-lg bg-red-600 text-white flex items-center justify-center shrink-0">
                <ShieldAlert size={20} />
              </div>
              <div>
                <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-red-700">
                  {lang === 'ar' ? 'إنذار طوارئ عاجل' : 'CRITICAL RED-FLAG EMERGENCY'}
                </span>
                <h2 className="text-xl font-bold text-red-950">{t(lang, 'emergency_title')}</h2>
              </div>
            </div>
            <a
              href="tel:123"
              className="inline-flex items-center justify-center gap-2 px-5 py-2.5 bg-red-600 hover:bg-red-700 text-white rounded-md text-sm font-bold font-mono tabular-nums shrink-0"
            >
              <PhoneCall size={15} />
              <span>{lang === 'ar' ? 'اتصل بالإسعاف: 123' : 'Call Ambulance: 123'}</span>
            </a>
          </div>

          <p className="text-sm text-red-900 leading-relaxed">{t(lang, 'emergency_body')}</p>
          {assessment.emergency_instructions && (
            <p className="text-sm font-semibold text-red-950 bg-white/80 p-3 rounded-lg border border-red-200">
              {assessment.emergency_instructions}
            </p>
          )}

          {nearbyProviders.length > 0 && (
            <div className="space-y-3 pt-2">
              <h3 className="text-sm font-bold text-red-950">
                {lang === 'ar' ? 'أقرب أقسام الطوارئ والمستشفيات:' : 'Nearest Emergency Facilities:'}
              </h3>
              <ProviderCards providers={nearbyProviders.filter(p => p.is_emergency).slice(0, 3)} />
            </div>
          )}

          <button type="button" className="btn-ghost" onClick={resetAssessment}>
            {lang === 'ar' ? 'العودة وتعديل الأعراض' : 'Go Back'}
          </button>
        </div>
      )}

      {/* ── Batch Follow-Up Discriminative Questions Panel ────── */}
      {assessment?.status === 'more_symptoms_needed' && (
        <div className="bg-white p-5 sm:p-6 rounded-xl border border-slate-200/90 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
            <span className="font-bold text-slate-900 text-sm flex items-center gap-2">
              <Activity size={16} className="text-teal-700" />
              <span>{t(lang, 'batch_followup_title')}</span>
            </span>
            <span className="text-xs font-mono tabular-nums text-slate-500 bg-slate-100 px-2.5 py-0.5 rounded">
              {assessment.concept_count} {lang === 'ar' ? 'أعراض محددة' : 'concepts matched'}
            </span>
          </div>

          <p className="text-sm text-slate-600">{t(lang, 'batch_followup_subtitle')}</p>

          {(assessment.confirmed_symptoms_ar || assessment.confirmed_symptoms).length > 0 && (
            <div className="flex flex-wrap gap-1.5 items-center">
              <span className="text-xs font-semibold text-slate-500">{t(lang, 'confirmed_symptoms')}</span>
              {(lang === 'ar' && assessment.confirmed_symptoms_ar?.length
                ? assessment.confirmed_symptoms_ar
                : assessment.confirmed_symptoms.map(formatSymptomKeyEn)
              ).map((s, idx) => (
                <span key={idx} className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded text-xs font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
                  <CheckCircle size={12} /> {s}
                </span>
              ))}
            </div>
          )}

          <div className="space-y-2.5">
            {assessment.follow_up_questions.map((q: FollowUpQuestion, i: number) => {
              const questionLabel = lang === 'ar'
                ? (q.question_ar || `هل تعاني من ${q.symptom_ar || q.symptom}؟`)
                : (q.question_en || `Are you experiencing ${q.symptom_en || q.symptom}?`);
              const currentAnswer = batchAnswers[q.symptom];

              return (
                <div
                  key={i}
                  className={`p-3.5 rounded-lg border transition flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                    currentAnswer === true
                      ? 'bg-emerald-50/50 border-emerald-300'
                      : currentAnswer === false
                      ? 'bg-slate-50 border-slate-300'
                      : 'bg-white border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <p className="text-sm font-medium text-slate-900">{questionLabel}</p>
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      onClick={() => handleToggleBatchAnswer(q.symptom, true)}
                      className={`px-3 py-1.5 rounded-md text-xs font-semibold flex items-center gap-1.5 transition cursor-pointer ${
                        currentAnswer === true
                          ? 'bg-emerald-600 text-white'
                          : 'bg-slate-100 text-slate-700 hover:bg-emerald-50 hover:text-emerald-800'
                      }`}
                    >
                      <ThumbsUp size={12} /> {t(lang, 'yes')}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleToggleBatchAnswer(q.symptom, false)}
                      className={`px-3 py-1.5 rounded-md text-xs font-semibold flex items-center gap-1.5 transition cursor-pointer ${
                        currentAnswer === false
                          ? 'bg-slate-800 text-white'
                          : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                      }`}
                    >
                      <ThumbsDown size={12} /> {t(lang, 'no')}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="pt-4 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-3">
            <span className="font-mono tabular-nums text-xs text-slate-500">
              {Object.keys(batchAnswers).length} / {assessment.follow_up_questions.length}{' '}
              {lang === 'ar' ? 'إجابات' : 'answered'}
            </span>
            <div className="flex items-center gap-2 w-full sm:w-auto">
              <button type="button" className="btn-ghost text-xs" onClick={resetAssessment}>
                <RotateCcw size={13} /> {lang === 'ar' ? 'إعادة البدء' : 'Start Over'}
              </button>
              <button
                type="button"
                className="flex-1 sm:flex-none px-5 py-2 bg-teal-700 hover:bg-teal-800 text-white text-xs sm:text-sm font-semibold rounded-md flex items-center justify-center gap-2 transition cursor-pointer disabled:opacity-50"
                onClick={handleBatchSubmit}
                disabled={loading}
              >
                {loading ? <Loader size={15} className="spin" /> : <Search size={15} />}
                <span>{loading ? t(lang, 'analyzing') : t(lang, 'batch_submit_btn')}</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── Clinical Dossier Results View ─────────────────────── */}
      {assessment?.status === 'success' && (
        <div className="space-y-5">
          {/* Dossier Top Toolbar */}
          <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-200">
            <div>
              <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                {lang === 'ar'
                  ? `ملف الفرز السريري · رقم #${assessment.id}`
                  : `CLINICAL TRIAGE DOSSIER · ID #${assessment.id}`}
              </span>
              <h2 className="text-xl font-bold text-slate-900">{t(lang, 'result_title')}</h2>
            </div>
            <div className="flex items-center gap-2 patient-actions-bar" style={{ marginTop: 0, paddingTop: 0, borderTop: 0 }}>
              <button type="button" className="btn-secondary btn-sm" onClick={() => window.print()}>
                <Printer size={13} /> {t(lang, 'print_summary')}
              </button>
              <button type="button" className="btn-primary btn-sm" onClick={resetAssessment}>
                <RotateCcw size={13} /> {t(lang, 'start_new')}
              </button>
            </div>
          </div>

          {/* 1. Top Priority Urgency Banner */}
          <div
            className={`rounded-xl border p-4 flex flex-wrap items-center justify-between gap-3 ${
              urgencyIsEmergency
                ? 'bg-red-50 border-red-300 text-red-950'
                : urgencyIsImportant
                ? 'bg-amber-50/70 border-amber-300 text-amber-950'
                : 'bg-white border-slate-200/90 border-s-4 border-s-emerald-600 text-slate-900'
            }`}
          >
            <div className="flex items-center gap-3">
              {urgencyIsEmergency ? (
                <ShieldAlert size={20} className="text-red-600 shrink-0" />
              ) : urgencyIsImportant ? (
                <AlertTriangle size={20} className="text-amber-600 shrink-0" />
              ) : (
                <CheckCircle size={20} className="text-emerald-600 shrink-0" />
              )}
              <div>
                <div className="text-xs font-semibold text-slate-500">
                  {lang === 'ar' ? 'تصنيف الأولوية السريرية' : 'Triage Urgency Stratification'}
                </div>
                <div className="text-sm font-bold">
                  {lang === 'ar'
                    ? urgencyIsEmergency
                      ? 'حالة طارئة — توجه فوراً لأقرب قسم طوارئ'
                      : urgencyIsImportant
                      ? 'تستدعي فحصاً طبياً عاجلاً خلال 24 ساعة'
                      : 'حالة غير طارئة — يُنصح بمراجعة العيادة الخارجية المختصة'
                    : urgencyIsEmergency
                    ? 'Immediate Emergency Care Recommended'
                    : urgencyIsImportant
                    ? 'Urgent Outpatient Evaluation Recommended (Within 24h)'
                    : 'Routine Outpatient Specialty Consultation'}
                </div>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <UrgencyBadge urgency={lang === 'ar' ? (assessment.urgency_ar || assessment.urgency) : assessment.urgency} lang={lang} />
              <ConfidenceBadge level={assessment.confidence_level} levelAr={assessment.confidence_level_ar} lang={lang} />
            </div>
          </div>

          {/* 2. Physician Intake Sheet: Primary Assessment + Differential Calibration */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
            {/* Primary Clinical Impression (7 cols) */}
            <div className="lg:col-span-7 bg-white border border-slate-200/90 rounded-xl p-5 sm:p-6 space-y-5">
              <div className="space-y-1 pb-4 border-b border-slate-100">
                <span className="text-[11px] font-mono font-semibold text-slate-400 uppercase tracking-wider">
                  {lang === 'ar' ? 'الاحتمال السريري الأول' : 'PRIMARY CLINICAL IMPRESSION'}
                </span>
                <h3 className="text-2xl font-bold text-slate-900">
                  {lang === 'ar'
                    ? (assessment.top1_disease_ar || assessment.top1_name_ar || assessment.top1_disease)
                    : (assessment.top1_disease_en || assessment.top1_canonical || assessment.top1_disease)}
                </h3>
                {lang === 'ar' && assessment.top1_disease_en && (
                  <p className="font-mono text-xs text-slate-500" dir="ltr">{assessment.top1_disease_en}</p>
                )}
                <div className="pt-2 flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-semibold bg-teal-50 text-teal-800 border border-teal-200/80">
                    <Stethoscope size={13} />
                    <span>
                      {t(lang, 'specialty')}{' '}
                      {lang === 'ar'
                        ? (assessment.specialty_display_ar || assessment.specialty_ar || translateSpecialty(assessment.specialty, 'ar'))
                        : (assessment.specialty_display || translateSpecialty(assessment.specialty, 'en'))}
                    </span>
                  </span>
                  <span className="font-mono text-[11px] text-slate-500 bg-slate-100 px-2 py-1 rounded">
                    {lang === 'ar' ? 'MultinomialNB معاير' : 'Calibrated MultinomialNB'}
                  </span>
                </div>
              </div>

              <div className="space-y-1.5">
                <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">{t(lang, 'description')}</h4>
                <p className="text-sm text-slate-700 leading-relaxed">
                  {lang === 'ar' ? (assessment.description_ar || assessment.description) : (assessment.description_en || assessment.description)}
                </p>
              </div>

              <div className="space-y-2 pt-3 border-t border-slate-100">
                <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">{t(lang, 'precautions')}</h4>
                <ol className="list-decimal list-inside space-y-1.5 text-sm text-slate-700 leading-relaxed">
                  {(lang === 'ar'
                    ? (assessment.precautions_ar?.length ? assessment.precautions_ar : assessment.precautions)
                    : (assessment.precautions_en?.length ? assessment.precautions_en : assessment.precautions)
                  ).map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ol>
              </div>

              {/* Temporary Home-Care Guidance (Strictly suppressed when emergency) */}
              {!urgencyIsEmergency && (() => {
                const hcTips = lang === 'ar'
                  ? (assessment.home_care_tips_ar?.length ? assessment.home_care_tips_ar : assessment.home_care_tips_en || assessment.home_care_tips || [])
                  : (assessment.home_care_tips_en?.length ? assessment.home_care_tips_en : assessment.home_care_tips || []);
                const watchSigns = lang === 'ar'
                  ? (assessment.watch_out_signs_ar?.length ? assessment.watch_out_signs_ar : assessment.watch_out_signs_en || assessment.watch_out_signs || [])
                  : (assessment.watch_out_signs_en?.length ? assessment.watch_out_signs_en : assessment.watch_out_signs || []);
                if (!hcTips.length && !watchSigns.length) return null;
                return (
                  <div className="space-y-3 pt-3 border-t border-slate-100" data-testid="home-care-guidance-panel">
                    {hcTips.length > 0 && (
                      <div className="bg-teal-50/60 border border-teal-200/80 rounded-lg p-3.5 space-y-2">
                        <h4 className="text-xs font-bold text-teal-900 flex items-center gap-1.5">
                          <CheckCircle size={14} className="text-teal-700" />
                          <span>
                            {lang === 'ar' ? 'إرشادات مبدئية لحين زيارة الطبيب' : 'Temporary Home-Care Guidance (Until Doctor Visit)'}
                          </span>
                        </h4>
                        <ul className="list-disc list-inside space-y-1 text-xs sm:text-sm text-slate-800 leading-relaxed">
                          {hcTips.map((tip, idx) => (
                            <li key={idx}>{tip}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {watchSigns.length > 0 && (
                      <div className="bg-amber-50/70 border border-amber-200/90 rounded-lg p-3 space-y-1.5">
                        <h5 className="text-xs font-bold text-amber-900 flex items-center gap-1.5">
                          <AlertTriangle size={13} className="text-amber-700" />
                          <span>
                            {lang === 'ar' ? 'علامات إنذار تستدعي التوجه للطوارئ فوراً' : 'Watch-Out Signs (Seek Immediate ER Care)'}
                          </span>
                        </h5>
                        <ul className="list-disc list-inside space-y-1 text-xs text-amber-950 leading-relaxed">
                          {watchSigns.map((sign, idx) => (
                            <li key={idx}>{sign}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                );
              })()}
            </div>

            {/* Differential Candidates & Symptom Chart (5 cols) */}
            <div className="lg:col-span-5 space-y-4">
              {assessment.top3_diseases.length > 0 && (
                <div className="bg-white border border-slate-200/90 rounded-xl p-5 space-y-3.5">
                  <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
                    <h3 className="text-sm font-bold text-slate-900">{t(lang, 'differential')}</h3>
                    <span className="font-mono text-[10.5px] text-slate-400">
                      {lang === 'ar' ? 'التوجيه التفريقي' : 'TOP-3 RANKED'}
                    </span>
                  </div>

                  <div className="space-y-3">
                    {assessment.top3_diseases.map((d, i) => {
                      const pct = getCandidateDisplayWeight(d.confidence_level || assessment.confidence_level, i, assessment.top3_diseases.length);
                      return (
                        <div key={i} className="space-y-1">
                          <div className="flex items-center justify-between gap-2 text-xs">
                            <span className="font-semibold text-slate-900 truncate">
                              <span className="font-mono text-slate-400 me-1.5">#{i + 1}</span>
                              {lang === 'ar' ? (d.disease_ar || d.name_ar || d.disease) : (d.disease_en || d.canonical_name || d.disease)}
                            </span>
                            <span className="font-mono tabular-nums text-[11px] font-semibold text-teal-800 shrink-0">
                              {pct}%
                            </span>
                          </div>
                          <div className="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden">
                            <div
                              className={`h-full rounded-full ${i === 0 ? 'bg-teal-700' : i === 1 ? 'bg-teal-500/70' : 'bg-slate-400'}`}
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                          <div className="text-[11px] text-slate-500">
                            {lang === 'ar' ? (d.specialty_ar || translateSpecialty(d.specialty, 'ar')) : translateSpecialty(d.specialty, 'en')}
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  <p className="text-[11px] text-slate-400 pt-2 border-t border-slate-100 leading-relaxed">
                    {lang === 'ar'
                      ? 'النسب استرشادية مبنية على مطابقة الأعراض ومعايرة النموذج المرجعي (Synthetic-Trained Guidance) وليست تشخيصاً نهائياً.'
                      : 'Indicators reflect calibrated MultinomialNB symptom alignment (evaluated on synthetic clinical data); clinician exam required.'}
                  </p>
                </div>
              )}

              {/* Confirmed & Denied Symptoms Record */}
              <div className="bg-white border border-slate-200/90 rounded-xl p-4 space-y-3">
                {assessment.confirmed_symptoms.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-[11px] font-semibold text-slate-500 block">{t(lang, 'confirmed_symptoms')}</span>
                    <div className="flex flex-wrap gap-1.5">
                      {(lang === 'ar' && assessment.confirmed_symptoms_ar?.length
                        ? assessment.confirmed_symptoms_ar
                        : assessment.confirmed_symptoms.map(formatSymptomKeyEn)
                      ).map((s, idx) => (
                        <span key={idx} className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-emerald-50 text-emerald-800 border border-emerald-200">
                          <CheckCircle size={11} /> {s}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {assessment.denied_symptoms.length > 0 && (
                  <div className="space-y-1.5 pt-2 border-t border-slate-100">
                    <span className="text-[11px] font-semibold text-slate-500 block">{t(lang, 'denied_symptoms')}</span>
                    <div className="flex flex-wrap gap-1.5">
                      {(lang === 'ar' && assessment.denied_symptoms_ar?.length
                        ? assessment.denied_symptoms_ar
                        : assessment.denied_symptoms.map(formatSymptomKeyEn)
                      ).map((s, idx) => (
                        <span key={idx} className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-slate-100 text-slate-600 border border-slate-200">
                          <XCircle size={11} /> {s}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* 3. Providers Section (2 Private Clinics + 1 Hospital Rule) */}
          {nearbyProviders.length > 0 && (
            <section className="pt-5 border-t border-slate-200/90 space-y-4">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                      <Building2 size={18} className="text-teal-700" />
                      <span>{t(lang, 'suggested_providers')}</span>
                    </h3>
                    {nearbyProviders.some(p => p.source === 'live_osm' || p.source === 'osm_live') ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-sky-50 text-sky-800 border border-sky-200">
                        <MapPin size={11} />
                        <span>{lang === 'ar' ? 'بيانات خرائط حية' : 'Live Map Data'}</span>
                      </span>
                    ) : nearbyProviders.some(p => p.source === 'tabibak_delta_directory') ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
                        <MapPin size={11} />
                        <span>{lang === 'ar' ? 'دليل أطباء الدلتا ومستشفيات طنطا' : 'Delta Doctors & Local Hospitals'}</span>
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
                        <MapPin size={11} />
                        <span>{lang === 'ar' ? 'دليل طنطا المحلي' : 'Local Tanta Directory'}</span>
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">{t(lang, 'providers_sorted_gps')}</p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={handleDetectLocation}
                    disabled={gpsLoading}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 transition cursor-pointer"
                  >
                    <MapPin size={12} className="text-teal-700" />
                    <span>{gpsLoading ? t(lang, 'detecting_location') : (lang === 'ar' ? 'تحديد موقعي الحالي (GPS)' : 'Use My Location')}</span>
                  </button>

                  <div className="inline-flex flex-wrap rounded-md border border-slate-200 bg-white p-0.5 text-xs">
                    {QUICK_CITIES.map(city => (
                      <button
                        key={city.key}
                        type="button"
                        onClick={() => handleSetCity(city.coords)}
                        className={`px-2 py-1 rounded font-medium transition cursor-pointer ${
                          patientLat === city.coords[0] ? 'bg-slate-900 text-white' : 'text-slate-600 hover:text-slate-900'
                        }`}
                      >
                        {lang === 'ar' ? city.labelAr : city.labelEn}
                      </button>
                    ))}
                  </div>

                  <div className="inline-flex rounded-md border border-slate-200 bg-white p-0.5 text-xs">
                    <button
                      type="button"
                      onClick={() => setProviderTypeFilter('all')}
                      className={`px-2.5 py-1 rounded font-medium transition cursor-pointer ${
                        providerTypeFilter === 'all' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      {t(lang, 'type_all')}
                    </button>
                    <button
                      type="button"
                      onClick={() => setProviderTypeFilter('clinic')}
                      className={`px-2.5 py-1 rounded font-medium transition cursor-pointer ${
                        providerTypeFilter === 'clinic' ? 'bg-teal-700 text-white' : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      {t(lang, 'type_private_clinic')}
                    </button>
                    <button
                      type="button"
                      onClick={() => setProviderTypeFilter('hospital')}
                      className={`px-2.5 py-1 rounded font-medium transition cursor-pointer ${
                        providerTypeFilter === 'hospital' ? 'bg-slate-700 text-white' : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      {t(lang, 'type_hospital')}
                    </button>
                  </div>
                </div>
              </div>

              <ProvidersMap
                providers={filteredProviders}
                patientLat={assessment.patient_lat ?? patientLat}
                patientLng={assessment.patient_lng ?? patientLng}
              />

              <ProviderCards providers={filteredProviders} />
            </section>
          )}
        </div>
      )}
    </div>
  );
}
