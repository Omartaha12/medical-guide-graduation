import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { t } from '../i18n';
import { getAllProviders, getNearbyProviders } from '../api/client';
import type { HealthcareProviderOut } from '../types';
import ProviderCards from '../components/ProviderCards';
import ProvidersMap from '../components/ProvidersMap';
import { translateSpecialty } from '../utils/clinicalTranslations';
import { Map, MapPin, Filter, Search, Building2, Stethoscope, AlertTriangle } from 'lucide-react';

const SPECIALTIES = [
  'All', 'Cardiology', 'Internal Medicine', 'Pediatrics', 'Dermatology',
  'Orthopedics', 'Neurology', 'Pulmonology', 'ENT', 'ENT (Otolaryngology)',
  'Gastroenterology', 'Obstetrics & Gynecology (OB/GYN)', 'Obstetrics and Gynecology',
  'Emergency Medicine', 'Ophthalmology', 'Endocrinology', 'Urology', 'Nephrology',
  'Psychiatry', 'Oncology', 'Surgery',
];

const QUICK_CITIES: Array<{ key: string; labelAr: string; labelEn: string; coords: [number, number] }> = [
  { key: 'Tanta', labelAr: 'طنطا', labelEn: 'Tanta', coords: [30.7965, 31.0004] },
  { key: 'Shebin El-Kom', labelAr: 'شبين الكوم', labelEn: 'Shebin El-Kom', coords: [30.5586, 31.0119] },
  { key: 'Menouf', labelAr: 'منوف', labelEn: 'Menouf', coords: [30.4658, 30.9315] },
  { key: 'Banha', labelAr: 'بنها', labelEn: 'Banha', coords: [30.4648, 31.1832] },
  { key: 'El-Mahalla El-Kubra', labelAr: 'المحلة الكبرى', labelEn: 'El-Mahalla El-Kubra', coords: [30.9685, 31.1636] },
  { key: 'Berket El-Sabaa', labelAr: 'بركة السبع', labelEn: 'Berket El-Sabaa', coords: [30.6318, 31.0782] },
  { key: 'Cairo', labelAr: 'القاهرة', labelEn: 'Cairo', coords: [30.0444, 31.2357] },
  { key: 'Alexandria', labelAr: 'الإسكندرية', labelEn: 'Alexandria', coords: [31.2001, 29.9187] },
  { key: 'Mansoura', labelAr: 'المنصورة', labelEn: 'Mansoura', coords: [31.0409, 31.3785] },
  { key: 'Zagazig', labelAr: 'الزقازيق', labelEn: 'Zagazig', coords: [30.5877, 31.5020] },
  { key: 'Assiut', labelAr: 'أسيوط', labelEn: 'Assiut', coords: [27.1809, 31.1837] },
];

export default function ProvidersPage() {
  const { lang } = useApp();
  const isRtl = lang === 'ar';
  const [searchParams] = useSearchParams();
  const initialSpecialty = searchParams.get('specialty') || '';

  const [providers, setProviders] = useState<HealthcareProviderOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [specialty, setSpecialty] = useState(initialSpecialty);
  const [cityFilter, setCityFilter] = useState('all');
  const [providerType, setProviderType] = useState<'all' | 'private_clinic' | 'hospital'>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [isEmergency, setIsEmergency] = useState<boolean | undefined>(undefined);
  const [patientLat, setPatientLat] = useState<number | undefined>();
  const [patientLng, setPatientLng] = useState<number | undefined>();
  const [gpsLoading, setGpsLoading] = useState(false);

  useEffect(() => {
    const spec = searchParams.get('specialty');
    if (spec) {
      setSpecialty(spec);
    }
  }, [searchParams]);

  const loadProviders = async () => {
    setLoading(true);
    setError(null);
    try {
      let data: HealthcareProviderOut[];
      const activeCity = cityFilter !== 'all' ? cityFilter : undefined;
      const activeType = providerType !== 'all' ? providerType : undefined;
      const activeSpec = specialty && specialty !== 'All' ? specialty : undefined;

      if (patientLat && patientLng) {
        data = await getNearbyProviders({
          latitude: patientLat,
          longitude: patientLng,
          specialty: activeSpec,
          city: activeCity,
          provider_type: activeType,
          is_emergency: isEmergency,
          include_live_map: true,
          radius_km: 8.0,
          limit: 50,
        });
      } else {
        data = await getAllProviders({
          specialty: activeSpec,
          city: activeCity,
          provider_type: activeType,
          is_emergency: isEmergency,
          search: searchQuery.trim() || undefined,
        });
      }

      // If user typed a search query with GPS active, filter client-side as well
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase().trim();
        data = data.filter(p =>
          p.facility_name.toLowerCase().includes(q) ||
          p.doctor_name.toLowerCase().includes(q) ||
          p.specialty.toLowerCase().includes(q) ||
          p.address.toLowerCase().includes(q)
        );
      }

      // Enforce the 2 Private Clinics + 1 Hospital recommendation rule at the top of results
      if (activeType === undefined && !isEmergency && data.length > 0) {
        const clinics = data.filter(p => p.provider_type === 'private_clinic');
        const hospitals = data.filter(p => p.provider_type === 'hospital');
        const top2Clinics = clinics.slice(0, 2);
        const top1Hospital = hospitals.slice(0, 1);
        const pickedIds = new Set([...top2Clinics, ...top1Hospital].map(p => p.id));
        const remaining = data.filter(p => !pickedIds.has(p.id));
        data = [...top2Clinics, ...top1Hospital, ...remaining];
      }

      setProviders(data);
    } catch (e: unknown) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProviders();
  }, [specialty, cityFilter, providerType, isEmergency, patientLat, patientLng]);

  const handleDetectLocation = () => {
    if (!navigator.geolocation) {
      alert(lang === 'ar' ? 'تحديد الموقع الجغرافي غير مدعوم في متصفحك' : 'Geolocation not supported');
      return;
    }
    setGpsLoading(true);
    navigator.geolocation.getCurrentPosition(
      pos => {
        setPatientLat(pos.coords.latitude);
        setPatientLng(pos.coords.longitude);
        setGpsLoading(false);
      },
      () => {
        alert(lang === 'ar' ? 'تعذر الوصول إلى موقعك' : 'Could not get location');
        setGpsLoading(false);
      }
    );
  };

  return (
    <div className="providers-page max-w-7xl mx-auto px-4 py-8" dir={isRtl ? 'rtl' : 'ltr'}>
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <div>
          <h2 className="page-title text-2xl font-extrabold text-slate-900 flex items-center gap-2">
            <Map size={24} className="text-teal-700"/> {t(lang, 'providers_title')}
          </h2>
          <p className="text-sm text-slate-600 mt-1">
            {t(lang, 'providers_subtitle')}
          </p>
        </div>

        {/* Facility Type Selector Pills */}
        <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 text-sm shadow-xs self-start">
          <button
            type="button"
            onClick={() => setProviderType('all')}
            className={`px-3 py-1.5 rounded-lg font-semibold transition ${
              providerType === 'all'
                ? 'bg-slate-900 text-white shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            {t(lang, 'type_all')}
          </button>
          <button
            type="button"
            onClick={() => setProviderType('private_clinic')}
            className={`px-3 py-1.5 rounded-lg font-semibold flex items-center gap-1.5 transition ${
              providerType === 'private_clinic'
                ? 'bg-teal-700 text-white shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Stethoscope size={14} />
            {t(lang, 'type_private_clinic')}
          </button>
          <button
            type="button"
            onClick={() => setProviderType('hospital')}
            className={`px-3 py-1.5 rounded-lg font-semibold flex items-center gap-1.5 transition ${
              providerType === 'hospital'
                ? 'bg-blue-700 text-white shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Building2 size={14} />
            {t(lang, 'type_hospital')}
          </button>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="providers-filters bg-white p-4 rounded-xl border border-slate-200 shadow-xs mb-6 space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {/* Search box */}
          <div className="relative">
            <Search size={15} className="absolute top-2.5 start-3 text-slate-400 pointer-events-none" />
            <input
              type="text"
              placeholder={t(lang, 'search_provider')}
              className="w-full ps-9 pe-3 py-2 bg-slate-50 border border-slate-200 rounded-md text-sm focus:outline-teal-700"
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              onKeyDown={e => { if (e.key === 'Enter') loadProviders(); }}
            />
          </div>

          {/* Specialty Dropdown */}
          <div className="filter-group flex items-center gap-2">
            <Filter size={15} className="text-slate-500 shrink-0"/>
            <select
              className="form-input filter-select w-full py-2 bg-slate-50 border border-slate-200 rounded-md text-sm text-slate-800 focus:outline-teal-700"
              value={specialty}
              onChange={e => setSpecialty(e.target.value)}
            >
              {SPECIALTIES.map(s => (
                <option key={s} value={s === 'All' ? '' : s}>
                  {s === 'All' ? t(lang, 'filter_all_specialties') : translateSpecialty(s, lang)}
                </option>
              ))}
            </select>
          </div>

          {/* Emergency Only Toggle */}
          <div className="flex items-center">
            <label className="toggle-label flex items-center gap-2 text-sm font-medium text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                className="w-4 h-4 text-red-600 rounded border-slate-300"
                checked={isEmergency === true}
                onChange={e => setIsEmergency(e.target.checked ? true : undefined)}
              />
              <span className="inline-flex items-center gap-1.5 text-red-700 font-semibold">
                <AlertTriangle size={14} />
                <span>{t(lang, 'emergency_only')}</span>
              </span>
            </label>
          </div>
        </div>

        {/* City Coordinate Presets & Live GPS */}
        <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            <span className="font-semibold text-slate-500 ml-1">{lang === 'ar' ? 'المدينة / البحث الحي:' : 'Egypt City Presets:'}</span>
            <button
              type="button"
              onClick={() => { setCityFilter('all'); setPatientLat(undefined); setPatientLng(undefined); }}
              className={`px-3 py-1 rounded-full font-medium transition ${
                cityFilter === 'all' && !patientLat
                  ? 'bg-teal-700 text-white shadow-xs'
                  : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              {t(lang, 'city_all')}
            </button>
            {QUICK_CITIES.map(c => (
              <button
                key={c.key}
                type="button"
                onClick={() => {
                  setCityFilter('all');
                  setPatientLat(c.coords[0]);
                  setPatientLng(c.coords[1]);
                }}
                className={`px-3 py-1 rounded-full font-medium transition ${
                  patientLat === c.coords[0]
                    ? 'bg-teal-700 text-white shadow-xs'
                    : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                }`}
              >
                {lang === 'ar' ? c.labelAr : c.labelEn}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2">
            {!loading && providers.length > 0 && (
              providers.some(p => p.source === 'live_osm' || p.source === 'osm_live') ? (
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-sky-50 text-sky-800 border border-sky-200">
                  <MapPin size={11} />
                  <span>{lang === 'ar' ? 'بيانات خرائط حية' : 'Live Map Data'}</span>
                </span>
              ) : providers.some(p => p.source === 'tabibak_delta_directory') ? (
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
                  <MapPin size={11} />
                  <span>{lang === 'ar' ? 'دليل أطباء الدلتا ومستشفيات طنطا' : 'Delta Doctors Directory'}</span>
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
                  <MapPin size={11} />
                  <span>{lang === 'ar' ? 'دليل طنطا المحلي' : 'Local Tanta Directory'}</span>
                </span>
              )
            )}
            <button
              className="btn-location btn-sm py-1 px-3 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
              onClick={handleDetectLocation}
              disabled={gpsLoading}
            >
              <MapPin size={13} className="text-teal-700"/>
              {gpsLoading ? t(lang, 'detecting_location') : (lang === 'ar' ? 'تحديد موقعي الحالي (GPS)' : 'Use My Location')}
            </button>
            {patientLat && (
              <button
                type="button"
                className="text-xs text-red-600 hover:underline"
                onClick={() => { setPatientLat(undefined); setPatientLng(undefined); }}
              >
                {lang === 'ar' ? 'إلغاء الموقع' : 'Clear GPS'}
              </button>
            )}
          </div>
        </div>
      </div>

      {error && <div className="error-box p-3 bg-red-50 border border-red-200 text-red-800 rounded-lg text-sm mb-4">{error}</div>}
      {loading && <p className="loading-text text-center text-slate-500 py-6 font-medium">{lang === 'ar' ? 'جاري تحميل المنشآت الطبية...' : 'Loading healthcare providers...'}</p>}

      {/* Map */}
      {!loading && providers.length > 0 && (
        <div className="mb-6">
          <ProvidersMap providers={providers} patientLat={patientLat} patientLng={patientLng} />
        </div>
      )}

      {/* Cards */}
      {!loading && <ProviderCards providers={providers} />}
    </div>
  );
}
