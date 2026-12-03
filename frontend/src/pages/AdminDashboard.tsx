import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { t } from '../i18n';
import { adminService } from '../api/client';
import type {
  AdminDashboardStats, HealthcareProviderOut, HealthcareProviderCreate,
  SpecialtyOut, SpecialtyCreate, SymptomConditionOut, SymptomConditionCreate,
  AssessmentOut, UserOut, SiteSettingOut
} from '../types';
import {
  ShieldCheck, Hospital, Stethoscope, ListChecks, FileText, Users,
  Plus, Edit, Trash2, X, Check, Search, AlertCircle, Clock, MapPin, Phone,
  Settings as SettingsIcon, Building2, Globe, Save
} from 'lucide-react';

export default function AdminDashboard() {
  const { lang } = useApp();
  const isRtl = lang === 'ar';

  const [activeTab, setActiveTab] = useState<'stats' | 'providers' | 'specialties' | 'symptoms' | 'assessments' | 'users' | 'settings'>('stats');
  const [stats, setStats] = useState<AdminDashboardStats | null>(null);
  const [providers, setProviders] = useState<HealthcareProviderOut[]>([]);
  const [specialties, setSpecialties] = useState<SpecialtyOut[]>([]);
  const [symptoms, setSymptoms] = useState<SymptomConditionOut[]>([]);
  const [assessments, setAssessments] = useState<AssessmentOut[]>([]);
  const [users, setUsers] = useState<UserOut[]>([]);
  const [settings, setSettings] = useState<SiteSettingOut[]>([]);
  const [settingValues, setSettingValues] = useState<Record<string, string>>({});

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  // Modals state
  const [providerModalOpen, setProviderModalOpen] = useState(false);
  const [editingProviderId, setEditingProviderId] = useState<number | null>(null);
  const [providerForm, setProviderForm] = useState<HealthcareProviderCreate>({
    doctor_name: '',
    doctor_title: 'استشاري',
    specialty: '',
    facility_name: '',
    facility_type: 'Clinic',
    provider_type: 'private_clinic',
    city: 'Tanta',
    governorate: 'Gharbia',
    address: '',
    phone: '',
    rating: 4.8,
    availability_timeframe: 'السبت - الأربعاء: 5:00 م - 10:00 م (Sat-Wed: 5:00 PM - 10:00 PM)',
    latitude: 30.7950,
    longitude: 31.0000,
    is_emergency: false,
    is_sample: false
  });

  const [specialtyModalOpen, setSpecialtyModalOpen] = useState(false);
  const [editingSpecialtyId, setEditingSpecialtyId] = useState<number | null>(null);
  const [specialtyForm, setSpecialtyForm] = useState<SpecialtyCreate>({
    name_en: '',
    name_ar: '',
    description: ''
  });

  const [symptomModalOpen, setSymptomModalOpen] = useState(false);
  const [editingSymptomId, setEditingSymptomId] = useState<number | null>(null);
  const [symptomForm, setSymptomForm] = useState<SymptomConditionCreate>({
    name_en: '',
    name_ar: '',
    category: 'symptom',
    related_specialty: '',
    severity_weight: 1.0
  });

  const showNotification = (msg: string) => {
    setSuccessMsg(msg);
    setTimeout(() => setSuccessMsg(null), 3500);
  };

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      if (activeTab === 'stats') {
        const data = await adminService.getStats();
        setStats(data);
      } else if (activeTab === 'providers') {
        const data = await adminService.listProviders(0, 200);
        setProviders(data);
      } else if (activeTab === 'specialties') {
        const data = await adminService.listSpecialties();
        setSpecialties(data);
      } else if (activeTab === 'symptoms') {
        const data = await adminService.listSymptoms();
        setSymptoms(data);
      } else if (activeTab === 'assessments') {
        const data = await adminService.listAssessments();
        setAssessments(data);
      } else if (activeTab === 'users') {
        const data = await adminService.listUsers();
        setUsers(data);
      } else if (activeTab === 'settings') {
        const data = await adminService.listSettings();
        setSettings(data);
        const map: Record<string, string> = {};
        data.forEach(s => { map[s.key] = s.value; });
        setSettingValues(map);
      }
    } catch (e: unknown) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [activeTab]);

  // Provider CRUD Handlers
  const handleSaveProvider = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingProviderId) {
        await adminService.updateProvider(editingProviderId, providerForm);
        showNotification(lang === 'ar' ? 'تم تحديث بيانات المنشأة بنجاح' : 'Provider updated successfully');
      } else {
        await adminService.createProvider(providerForm);
        showNotification(lang === 'ar' ? 'تمت إضافة المنشأة الطبية بنجاح' : 'Provider created successfully');
      }
      setProviderModalOpen(false);
      loadData();
    } catch (e: unknown) {
      setError((e as Error).message);
    }
  };

  const handleDeleteProvider = async (id: number) => {
    if (!window.confirm(t(lang, 'admin_delete_confirm'))) return;
    try {
      await adminService.deleteProvider(id);
      showNotification(lang === 'ar' ? 'تم حذف المنشأة' : 'Provider deleted');
      loadData();
    } catch (e: unknown) {
      setError((e as Error).message);
    }
  };

  const openEditProvider = (p: HealthcareProviderOut) => {
    setEditingProviderId(p.id);
    setProviderForm({
      doctor_name: p.doctor_name,
      doctor_title: p.doctor_title || 'استشاري',
      specialty: p.specialty,
      facility_name: p.facility_name,
      facility_type: p.facility_type || 'Clinic',
      provider_type: (p.provider_type as 'private_clinic' | 'hospital') || (p.facility_type?.toLowerCase().includes('clinic') ? 'private_clinic' : 'hospital'),
      city: p.city || 'Tanta',
      governorate: p.governorate || 'Gharbia',
      address: p.address,
      phone: p.phone,
      rating: p.rating || 4.8,
      availability_timeframe: p.availability_timeframe || '',
      latitude: p.latitude,
      longitude: p.longitude,
      is_emergency: p.is_emergency,
      is_sample: p.is_sample
    });
    setProviderModalOpen(true);
  };

  const openNewProvider = () => {
    setEditingProviderId(null);
    setProviderForm({
      doctor_name: '',
      doctor_title: 'استشاري',
      specialty: '',
      facility_name: '',
      facility_type: 'Clinic',
      provider_type: 'private_clinic',
      city: 'Tanta',
      governorate: 'Gharbia',
      address: '',
      phone: '',
      rating: 4.8,
      availability_timeframe: 'السبت - الأربعاء: 5:00 م - 10:00 م (Sat-Wed: 5:00 PM - 10:00 PM)',
      latitude: 30.7950,
      longitude: 31.0000,
      is_emergency: false,
      is_sample: false
    });
    setProviderModalOpen(true);
  };

  // Site Settings Handlers
  const handleSaveSetting = async (key: string) => {
    try {
      const val = settingValues[key];
      const settingObj = settings.find(s => s.key === key);
      await adminService.updateSetting(key, { value: val, description: settingObj?.description });
      showNotification(lang === 'ar' ? `تم تحديث الإعداد "${key}" بنجاح` : `Setting "${key}" updated successfully`);
      const updated = await adminService.listSettings();
      setSettings(updated);
    } catch (e: unknown) {
      setError((e as Error).message);
    }
  };

  // Specialty CRUD Handlers
  const handleSaveSpecialty = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingSpecialtyId) {
        await adminService.updateSpecialty(editingSpecialtyId, specialtyForm);
        showNotification(lang === 'ar' ? 'تم تحديث التخصص' : 'Specialty updated');
      } else {
        await adminService.createSpecialty(specialtyForm);
        showNotification(lang === 'ar' ? 'تمت إضافة التخصص' : 'Specialty created');
      }
      setSpecialtyModalOpen(false);
      loadData();
    } catch (e: unknown) {
      setError((e as Error).message);
    }
  };

  const handleDeleteSpecialty = async (id: number) => {
    if (!window.confirm(t(lang, 'admin_delete_confirm'))) return;
    try {
      await adminService.deleteSpecialty(id);
      showNotification(lang === 'ar' ? 'تم حذف التخصص' : 'Specialty deleted');
      loadData();
    } catch (e: unknown) {
      setError((e as Error).message);
    }
  };

  // Symptom CRUD Handlers
  const handleSaveSymptom = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingSymptomId) {
        await adminService.updateSymptom(editingSymptomId, symptomForm);
        showNotification(lang === 'ar' ? 'تم تحديث السجل' : 'Symptom updated');
      } else {
        await adminService.createSymptom(symptomForm);
        showNotification(lang === 'ar' ? 'تمت إضافة العرض بنجاح' : 'Symptom created');
      }
      setSymptomModalOpen(false);
      loadData();
    } catch (e: unknown) {
      setError((e as Error).message);
    }
  };

  const handleDeleteSymptom = async (id: number) => {
    if (!window.confirm(t(lang, 'admin_delete_confirm'))) return;
    try {
      await adminService.deleteSymptom(id);
      showNotification(lang === 'ar' ? 'تم حذف السجل' : 'Symptom deleted');
      loadData();
    } catch (e: unknown) {
      setError((e as Error).message);
    }
  };

  // Delete Assessment
  const handleDeleteAssessment = async (id: number) => {
    if (!window.confirm(t(lang, 'admin_delete_confirm'))) return;
    try {
      await adminService.deleteAssessment(id);
      showNotification(lang === 'ar' ? 'تم حذف التقييم' : 'Assessment deleted');
      loadData();
    } catch (e: unknown) {
      setError((e as Error).message);
    }
  };

  // Delete User
  const handleDeleteUser = async (id: number) => {
    if (!window.confirm(t(lang, 'admin_delete_confirm'))) return;
    try {
      await adminService.deleteUser(id);
      showNotification(lang === 'ar' ? 'تم حذف المستخدم' : 'User deleted');
      loadData();
    } catch (e: unknown) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="admin-page max-w-7xl mx-auto px-4 py-8" dir={isRtl ? 'rtl' : 'ltr'}>
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8 pb-4 border-b border-gray-200 dark:border-gray-800">
        <div>
          <h1 className="text-2xl font-black text-teal-900 dark:text-teal-100 flex items-center gap-2">
            <ShieldCheck size={28} className="text-teal-700" />
            {t(lang, 'admin_dashboard')}
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            {lang === 'ar' ? 'التحكم الإداري الكامل والفرز السريري لقواعد البيانات والمستشفيات' : 'Full CRUD administration, provider registry & system datasets'}
          </p>
        </div>
      </div>

      {/* Notifications */}
      {error && (
        <div className="mb-6 p-4 rounded-xl bg-red-50 border border-red-200 text-red-800 flex items-center gap-3">
          <AlertCircle size={20} className="shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {successMsg && (
        <div className="mb-6 p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 flex items-center gap-3">
          <Check size={20} className="shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2 mb-6 border-b border-gray-200 dark:border-gray-800 pb-3">
        <button
          className={`px-4 py-2 rounded-lg font-bold text-sm flex items-center gap-2 transition-all ${activeTab === 'stats' ? 'bg-teal-800 text-white shadow-sm' : 'bg-gray-100 hover:bg-gray-200 text-gray-700'}`}
          onClick={() => setActiveTab('stats')}
        >
          <ShieldCheck size={16} /> {t(lang, 'admin_tab_stats')}
        </button>
        <button
          className={`px-4 py-2 rounded-lg font-bold text-sm flex items-center gap-2 transition-all ${activeTab === 'providers' ? 'bg-teal-800 text-white shadow-sm' : 'bg-gray-100 hover:bg-gray-200 text-gray-700'}`}
          onClick={() => setActiveTab('providers')}
        >
          <Hospital size={16} /> {t(lang, 'admin_tab_providers')}
        </button>
        <button
          className={`px-4 py-2 rounded-lg font-bold text-sm flex items-center gap-2 transition-all ${activeTab === 'specialties' ? 'bg-teal-800 text-white shadow-sm' : 'bg-gray-100 hover:bg-gray-200 text-gray-700'}`}
          onClick={() => setActiveTab('specialties')}
        >
          <Stethoscope size={16} /> {t(lang, 'admin_tab_specialties')}
        </button>
        <button
          className={`px-4 py-2 rounded-lg font-bold text-sm flex items-center gap-2 transition-all ${activeTab === 'symptoms' ? 'bg-teal-800 text-white shadow-sm' : 'bg-gray-100 hover:bg-gray-200 text-gray-700'}`}
          onClick={() => setActiveTab('symptoms')}
        >
          <ListChecks size={16} /> {t(lang, 'admin_tab_symptoms')}
        </button>
        <button
          className={`px-4 py-2 rounded-lg font-bold text-sm flex items-center gap-2 transition-all ${activeTab === 'assessments' ? 'bg-teal-800 text-white shadow-sm' : 'bg-gray-100 hover:bg-gray-200 text-gray-700'}`}
          onClick={() => setActiveTab('assessments')}
        >
          <FileText size={16} /> {t(lang, 'admin_tab_assessments')}
        </button>
        <button
          className={`px-4 py-2 rounded-lg font-bold text-sm flex items-center gap-2 transition-all ${activeTab === 'users' ? 'bg-teal-800 text-white shadow-sm' : 'bg-gray-100 hover:bg-gray-200 text-gray-700'}`}
          onClick={() => setActiveTab('users')}
        >
          <Users size={16} /> {t(lang, 'admin_tab_users')}
        </button>
        <button
          className={`px-4 py-2 rounded-lg font-bold text-sm flex items-center gap-2 transition-all ${activeTab === 'settings' ? 'bg-teal-800 text-white shadow-sm' : 'bg-gray-100 hover:bg-gray-200 text-gray-700'}`}
          onClick={() => setActiveTab('settings')}
        >
          <SettingsIcon size={16} /> {t(lang, 'admin_tab_settings')}
        </button>
      </div>

      {loading && <p className="text-center py-12 text-gray-500">{lang === 'ar' ? 'جاري التحميل...' : 'Loading...'}</p>}

      {/* ── TAB 1: Stats ────────────────────────────────────────── */}
      {!loading && activeTab === 'stats' && stats && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-5 rounded-2xl bg-white border border-gray-200 shadow-sm">
              <span className="text-xs font-bold text-gray-400 block mb-1">{t(lang, 'admin_total_providers')}</span>
              <span className="text-3xl font-black text-teal-800">{stats.total_providers}</span>
              <span className="text-xs text-teal-700 font-semibold block mt-2">🩺 {stats.total_private_clinics || 0} {t(lang, 'admin_total_clinics')}</span>
            </div>
            <div className="p-5 rounded-2xl bg-white border border-gray-200 shadow-sm">
              <span className="text-xs font-bold text-gray-400 block mb-1">{t(lang, 'admin_emergency_count')}</span>
              <span className="text-3xl font-black text-red-700">{stats.emergency_facilities_count}</span>
              <span className="text-xs text-red-600 block mt-2">🚨 24/7 Acute Care</span>
            </div>
            <div className="p-5 rounded-2xl bg-white border border-gray-200 shadow-sm">
              <span className="text-xs font-bold text-gray-400 block mb-1">{t(lang, 'admin_total_specialties')}</span>
              <span className="text-3xl font-black text-teal-800">{stats.total_specialties}</span>
              <span className="text-xs text-gray-500 block mt-2">📋 {stats.total_symptoms} {t(lang, 'admin_total_symptoms')}</span>
            </div>
            <div className="p-5 rounded-2xl bg-white border border-gray-200 shadow-sm">
              <span className="text-xs font-bold text-gray-400 block mb-1">{t(lang, 'admin_total_assessments')}</span>
              <span className="text-3xl font-black text-teal-800">{stats.total_assessments}</span>
              <span className="text-xs text-gray-500 block mt-2">👥 {stats.total_users} {t(lang, 'admin_total_users')}</span>
            </div>
          </div>

          {/* Cities Breakdown */}
          {stats.cities_breakdown && Object.keys(stats.cities_breakdown).length > 0 && (
            <div className="p-6 rounded-2xl bg-white border border-gray-200 shadow-sm">
              <h3 className="text-base font-bold text-gray-800 mb-4 flex items-center gap-2">
                <Globe size={18} className="text-teal-700" />
                {t(lang, 'admin_cities_coverage')}
              </h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {Object.entries(stats.cities_breakdown).map(([city, count]) => (
                  <div key={city} className="p-3.5 rounded-xl bg-slate-50 border border-slate-100 flex justify-between items-center text-sm">
                    <span className="font-semibold text-slate-800">{city}</span>
                    <span className="font-bold bg-teal-100 text-teal-800 px-2.5 py-0.5 rounded-full text-xs">{count}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Specialties Breakdown */}
          <div className="p-6 rounded-2xl bg-white border border-gray-200 shadow-sm">
            <h3 className="text-base font-bold text-gray-800 mb-4">{lang === 'ar' ? 'توزيع المنشآت والعيادات حسب التخصص الطبي:' : 'Provider Distribution by Medical Specialty:'}</h3>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              {Object.entries(stats.specialties_breakdown).map(([spec, count]) => (
                <div key={spec} className="p-3 rounded-xl bg-gray-50 flex justify-between items-center text-sm">
                  <span className="font-medium text-gray-700">{spec}</span>
                  <span className="font-bold bg-teal-100 text-teal-800 px-2.5 py-0.5 rounded-full text-xs">{count}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ── TAB 2: Healthcare Providers CRUD ────────────────────── */}
      {!loading && activeTab === 'providers' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row justify-between gap-3">
            <div className="relative flex-1 max-w-md">
              <Search size={16} className="absolute left-3 top-3 text-gray-400" />
              <input
                type="text"
                placeholder={t(lang, 'admin_search_placeholder')}
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-4 py-2 rounded-xl border border-gray-200 text-sm focus:outline-teal-600"
              />
            </div>
            <button
              onClick={openNewProvider}
              className="px-4 py-2 bg-teal-800 hover:bg-teal-900 text-white rounded-xl font-bold text-sm flex items-center gap-2 self-start"
            >
              <Plus size={16} /> {t(lang, 'admin_btn_add')}
            </button>
          </div>

          <div className="overflow-x-auto rounded-2xl border border-gray-200 bg-white shadow-sm">
            <table className="w-full text-sm text-right">
              <thead className="bg-gray-50 text-xs font-bold text-gray-500 uppercase border-b border-gray-200">
                <tr>
                  <th className="px-4 py-3">#</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'المنشأة الطبية' : 'Facility'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'التخصص الطبي' : 'Specialty'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'مواعيد العمل (Availability)' : 'Working Hours'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'العنوان والهاتف' : 'Address & Phone'}</th>
                  <th className="px-4 py-3 text-center">{lang === 'ar' ? 'الإجراءات' : 'Actions'}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {providers
                  .filter(p => p.facility_name.toLowerCase().includes(searchQuery.toLowerCase()) || p.specialty.toLowerCase().includes(searchQuery.toLowerCase()) || p.doctor_name.toLowerCase().includes(searchQuery.toLowerCase()) || (p.city && p.city.toLowerCase().includes(searchQuery.toLowerCase())))
                  .map((p, idx) => {
                    const isClinic = p.provider_type === 'private_clinic' || p.facility_type?.toLowerCase().includes('clinic');
                    return (
                      <tr key={p.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3 text-gray-400 font-mono text-xs">{idx + 1}</td>
                        <td className="px-4 py-3 font-bold text-gray-900">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span>{p.facility_name}</span>
                            {isClinic ? (
                              <span className="text-[10px] bg-teal-50 text-teal-800 border border-teal-200 px-2 py-0.5 rounded font-semibold">
                                {lang === 'ar' ? 'عيادة خاصة' : 'Private Clinic'}
                              </span>
                            ) : (
                              <span className="text-[10px] bg-slate-100 text-slate-800 border border-slate-200 px-2 py-0.5 rounded font-semibold">
                                {lang === 'ar' ? 'مستشفى' : 'Hospital'}
                              </span>
                            )}
                            {p.is_emergency && <span className="text-[10px] bg-red-100 text-red-700 px-2 py-0.5 rounded-full font-bold">24/7 ER</span>}
                          </div>
                          <span className="block text-xs font-normal text-gray-600 mt-0.5">
                            {p.doctor_title ? `${p.doctor_title} / ` : ''}{p.doctor_name}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-teal-800 font-medium">{p.specialty}</td>
                        <td className="px-4 py-3 text-gray-700 text-xs">
                          <span className="inline-flex items-center gap-1 font-medium bg-teal-50 text-teal-900 px-2 py-1 rounded-md">
                            <Clock size={12} /> {p.availability_timeframe || (lang === 'ar' ? '9:00 ص - 9:00 م' : '9:00 AM - 9:00 PM')}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-xs text-gray-600">
                          <div className="flex items-center gap-1 font-medium"><MapPin size={11} className="text-teal-700" /> {p.address} ({p.city})</div>
                          <div className="flex items-center gap-1 mt-0.5 text-gray-800 font-mono"><Phone size={11} /> {p.phone}</div>
                        </td>
                        <td className="px-4 py-3 text-center">
                          <div className="inline-flex items-center gap-2">
                            <button
                              onClick={() => openEditProvider(p)}
                              className="p-1.5 rounded-lg bg-gray-100 hover:bg-gray-200 text-gray-700"
                              title={t(lang, 'admin_btn_edit')}
                            >
                              <Edit size={14} />
                            </button>
                            <button
                              onClick={() => handleDeleteProvider(p.id)}
                              className="p-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-600"
                              title={t(lang, 'admin_btn_delete')}
                            >
                              <Trash2 size={14} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── TAB 3: Specialties CRUD ─────────────────────────────── */}
      {!loading && activeTab === 'specialties' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="font-bold text-gray-800">{lang === 'ar' ? 'التخصصات الطبية المعتمدة في النظام' : 'Registered Medical Specialties'}</h3>
            <button
              onClick={() => {
                setEditingSpecialtyId(null);
                setSpecialtyForm({ name_en: '', name_ar: '', description: '' });
                setSpecialtyModalOpen(true);
              }}
              className="px-4 py-2 bg-teal-800 text-white rounded-xl font-bold text-sm flex items-center gap-2"
            >
              <Plus size={16} /> {t(lang, 'admin_btn_add')}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {specialties.map(s => (
              <div key={s.id} className="p-5 rounded-2xl bg-white border border-gray-200 shadow-sm flex justify-between items-start">
                <div>
                  <h4 className="font-bold text-base text-gray-900">{s.name_ar}</h4>
                  <p className="text-xs font-mono text-teal-700">{s.name_en}</p>
                  {s.description && <p className="text-xs text-gray-500 mt-2">{s.description}</p>}
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => {
                      setEditingSpecialtyId(s.id);
                      setSpecialtyForm({ name_en: s.name_en, name_ar: s.name_ar, description: s.description || '' });
                      setSpecialtyModalOpen(true);
                    }}
                    className="p-1.5 rounded-lg bg-gray-100 hover:bg-gray-200 text-gray-700"
                  >
                    <Edit size={14} />
                  </button>
                  <button
                    onClick={() => handleDeleteSpecialty(s.id)}
                    className="p-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-600"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── TAB 4: Symptoms & Conditions CRUD ───────────────────── */}
      {!loading && activeTab === 'symptoms' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="font-bold text-gray-800">{lang === 'ar' ? 'مجموعة بيانات الأعراض والأمراض للفرز السريري' : 'Triage Symptoms & Conditions Dataset'}</h3>
            <button
              onClick={() => {
                setEditingSymptomId(null);
                setSymptomForm({ name_en: '', name_ar: '', category: 'symptom', related_specialty: '', severity_weight: 1.0 });
                setSymptomModalOpen(true);
              }}
              className="px-4 py-2 bg-teal-800 text-white rounded-xl font-bold text-sm flex items-center gap-2"
            >
              <Plus size={16} /> {t(lang, 'admin_btn_add')}
            </button>
          </div>

          <div className="overflow-x-auto rounded-2xl border border-gray-200 bg-white shadow-sm">
            <table className="w-full text-sm text-right">
              <thead className="bg-gray-50 text-xs font-bold text-gray-500 uppercase border-b border-gray-200">
                <tr>
                  <th className="px-4 py-3">#</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'الاسم بالإنجليزية' : 'Name (EN)'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'الاسم بالعربية' : 'Name (AR)'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'النوع' : 'Category'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'التخصص المرتبط' : 'Specialty'}</th>
                  <th className="px-4 py-3 text-center">{lang === 'ar' ? 'الإجراءات' : 'Actions'}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {symptoms.map((symp, idx) => (
                  <tr key={symp.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 text-gray-400 font-mono text-xs">{idx + 1}</td>
                    <td className="px-4 py-3 font-bold font-mono text-xs text-gray-900">{symp.name_en}</td>
                    <td className="px-4 py-3 text-gray-800 font-medium">{symp.name_ar || '-'}</td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-0.5 rounded-full font-bold ${symp.category === 'condition' ? 'bg-amber-100 text-amber-800' : 'bg-blue-100 text-blue-800'}`}>
                        {symp.category}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-600">{symp.related_specialty || '-'}</td>
                    <td className="px-4 py-3 text-center">
                      <button
                        onClick={() => handleDeleteSymptom(symp.id)}
                        className="p-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-600"
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── TAB 5: Assessments Management ───────────────────────── */}
      {!loading && activeTab === 'assessments' && (
        <div className="space-y-4">
          <h3 className="font-bold text-gray-800">{lang === 'ar' ? 'سجلات تقييمات المرضى في المنظومة' : 'Patient Clinical Assessments Log'}</h3>
          <div className="overflow-x-auto rounded-2xl border border-gray-200 bg-white shadow-sm">
            <table className="w-full text-sm text-right">
              <thead className="bg-gray-50 text-xs font-bold text-gray-500 uppercase border-b border-gray-200">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'التاريخ' : 'Date'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'الشكوى' : 'Complaint'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'التشخيص المقترح' : 'Diagnosis'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'الأولوية' : 'Urgency'}</th>
                  <th className="px-4 py-3 text-center">{lang === 'ar' ? 'الإجراءات' : 'Actions'}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {assessments.map(a => (
                  <tr key={a.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-mono text-xs text-gray-400">#{a.id}</td>
                    <td className="px-4 py-3 text-xs text-gray-500">{new Date(a.created_at).toLocaleDateString()}</td>
                    <td className="px-4 py-3 text-xs text-gray-800 max-w-xs truncate">{a.raw_text}</td>
                    <td className="px-4 py-3 font-bold text-teal-800 text-xs">{a.top1_name_ar || a.top1_disease || a.status}</td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-0.5 rounded-full font-bold ${a.urgency === 'Emergency' ? 'bg-red-100 text-red-800' : 'bg-emerald-100 text-emerald-800'}`}>
                        {a.urgency || 'Normal'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-center">
                      <button
                        onClick={() => handleDeleteAssessment(a.id)}
                        className="p-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-600"
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── TAB 6: Users Management ─────────────────────────────── */}
      {!loading && activeTab === 'users' && (
        <div className="space-y-4">
          <h3 className="font-bold text-gray-800">{lang === 'ar' ? 'حسابات المستخدمين المسجلين' : 'System User Accounts'}</h3>
          <div className="overflow-x-auto rounded-2xl border border-gray-200 bg-white shadow-sm">
            <table className="w-full text-sm text-right">
              <thead className="bg-gray-50 text-xs font-bold text-gray-500 uppercase border-b border-gray-200">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'الاسم' : 'Name'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'البريد الإلكتروني' : 'Email'}</th>
                  <th className="px-4 py-3">{lang === 'ar' ? 'الدور' : 'Role'}</th>
                  <th className="px-4 py-3 text-center">{lang === 'ar' ? 'الإجراءات' : 'Actions'}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {users.map(u => (
                  <tr key={u.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-mono text-xs text-gray-400">#{u.id}</td>
                    <td className="px-4 py-3 font-bold text-gray-900">{u.full_name}</td>
                    <td className="px-4 py-3 font-mono text-xs text-gray-600">{u.email}</td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2.5 py-0.5 rounded-full font-bold ${u.role === 'admin' ? 'bg-purple-100 text-purple-800' : 'bg-gray-100 text-gray-800'}`}>
                        {u.role}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-center">
                      {u.role !== 'admin' && (
                        <button
                          onClick={() => handleDeleteUser(u.id)}
                          className="p-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-600"
                        >
                          <Trash2 size={14} />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── TAB 7: Site Settings & Platform Content ─────────────── */}
      {!loading && activeTab === 'settings' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center mb-2">
            <div>
              <h3 className="font-bold text-gray-800 text-base">{t(lang, 'admin_tab_settings')}</h3>
              <p className="text-xs text-gray-500 mt-0.5">
                {lang === 'ar' ? 'التحكم بنصوص المنصة الرسمية والهوية والتنبيهات والخطوط الساخنة للطوارئ' : 'Configure platform titles, disclaimers, and emergency hotlines'}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4">
            {settings.map(s => (
              <div key={s.id} className="p-5 rounded-2xl bg-white border border-gray-200 shadow-xs">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-2">
                  <div>
                    <span className="font-mono text-xs font-bold text-teal-800 bg-teal-50 px-2.5 py-1 rounded">
                      {s.key}
                    </span>
                    {s.description && (
                      <p className="text-xs text-gray-500 mt-1 font-medium">{s.description}</p>
                    )}
                  </div>
                  {s.updated_at && (
                    <span className="text-[11px] text-gray-400">
                      {t(lang, 'setting_updated')}: {new Date(s.updated_at).toLocaleDateString()}
                    </span>
                  )}
                </div>

                <div className="flex flex-col sm:flex-row items-stretch gap-3 mt-3">
                  {s.value.length > 80 ? (
                    <textarea
                      rows={3}
                      className="flex-1 px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-teal-600 font-medium"
                      value={settingValues[s.key] ?? s.value}
                      onChange={e => setSettingValues({ ...settingValues, [s.key]: e.target.value })}
                    />
                  ) : (
                    <input
                      type="text"
                      className="flex-1 px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-teal-600 font-medium"
                      value={settingValues[s.key] ?? s.value}
                      onChange={e => setSettingValues({ ...settingValues, [s.key]: e.target.value })}
                    />
                  )}
                  <button
                    type="button"
                    onClick={() => handleSaveSetting(s.key)}
                    className="px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-bold shadow-xs flex items-center justify-center gap-1.5 self-end sm:self-auto shrink-0 transition"
                  >
                    <Save size={14} />
                    <span>{t(lang, 'admin_btn_save')}</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── MODAL: Provider Form ─────────────────────────────────── */}
      {providerModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-gray-900 rounded-3xl max-w-2xl w-full p-6 shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-center mb-5 pb-3 border-b border-gray-100">
              <h3 className="font-bold text-lg text-gray-900">
                {editingProviderId ? (lang === 'ar' ? 'تعديل بيانات المنشأة الطبية' : 'Edit Healthcare Provider') : (lang === 'ar' ? 'إضافة منشأة طبية جديدة' : 'Add New Provider')}
              </h3>
              <button onClick={() => setProviderModalOpen(false)} className="text-gray-400 hover:text-gray-600"><X size={20} /></button>
            </div>

            <form onSubmit={handleSaveProvider} className="space-y-4">
              {/* Provider Type & City */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1">{lang === 'ar' ? 'نوع المنشأة *' : 'Facility Type *'}</label>
                  <select
                    className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm bg-slate-50 font-medium"
                    value={providerForm.provider_type || 'private_clinic'}
                    onChange={e => setProviderForm({ ...providerForm, provider_type: e.target.value as 'private_clinic' | 'hospital' })}
                  >
                    <option value="private_clinic">{lang === 'ar' ? 'عيادة خاصة (Private Clinic)' : 'Private Clinic'}</option>
                    <option value="hospital">{lang === 'ar' ? 'مستشفى / مركز طبي (Hospital)' : 'Hospital / Medical Center'}</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1">{lang === 'ar' ? 'المدينة *' : 'City *'}</label>
                  <select
                    className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm bg-slate-50 font-medium"
                    value={providerForm.city || 'Tanta'}
                    onChange={e => setProviderForm({ ...providerForm, city: e.target.value })}
                  >
                    <option value="Tanta">{lang === 'ar' ? 'طنطا' : 'Tanta'}</option>
                    <option value="Shebin El-Kom">{lang === 'ar' ? 'شبين الكوم' : 'Shebin El-Kom'}</option>
                    <option value="Cairo">{lang === 'ar' ? 'القاهرة' : 'Cairo'}</option>
                    <option value="Alexandria">{lang === 'ar' ? 'الإسكندرية' : 'Alexandria'}</option>
                    <option value="Mansoura">{lang === 'ar' ? 'المنصورة' : 'Mansoura'}</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'اسم المنشأة / العيادة *' : 'Facility / Clinic Name *'}</label>
                  <input required className="w-full px-3 py-2 border rounded-xl text-sm" value={providerForm.facility_name} onChange={e => setProviderForm({ ...providerForm, facility_name: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'الدرجة العلمية للطبيب' : 'Doctor Academic Title'}</label>
                  <select
                    className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm bg-slate-50 font-medium"
                    value={providerForm.doctor_title || 'استشاري'}
                    onChange={e => setProviderForm({ ...providerForm, doctor_title: e.target.value })}
                  >
                    <option value="أ.د">أ.د (أستاذ دكتور) / Prof. Dr.</option>
                    <option value="استشاري">استشاري / Consultant</option>
                    <option value="أخصائي">أخصائي / Specialist</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'اسم الطبيب *' : 'Doctor Name *'}</label>
                  <input required className="w-full px-3 py-2 border rounded-xl text-sm" value={providerForm.doctor_name} onChange={e => setProviderForm({ ...providerForm, doctor_name: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'التخصص الطبي *' : 'Specialty *'}</label>
                  <input required className="w-full px-3 py-2 border rounded-xl text-sm" value={providerForm.specialty} onChange={e => setProviderForm({ ...providerForm, specialty: e.target.value })} />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'رقم الهاتف *' : 'Phone *'}</label>
                <input required className="w-full px-3 py-2 border rounded-xl text-sm" value={providerForm.phone} onChange={e => setProviderForm({ ...providerForm, phone: e.target.value })} />
              </div>

              {/* Availability Timeframe Field */}
              <div>
                <label className="block text-xs font-bold text-gray-800 mb-1 flex items-center gap-1.5 text-teal-800">
                  <Clock size={14} />
                  {lang === 'ar' ? 'مواعيد وأيام العمل (Availability Timeframe) *' : 'Availability Timeframe (Days & Hours) *'}
                </label>
                <input
                  required
                  placeholder="السبت - الأربعاء: 5:00 م - 10:00 م"
                  className="w-full px-3 py-2 border border-teal-300 rounded-xl text-sm bg-teal-50/30 font-medium"
                  value={providerForm.availability_timeframe}
                  onChange={e => setProviderForm({ ...providerForm, availability_timeframe: e.target.value })}
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'العنوان الفعلي الكامل *' : 'Full Physical Address *'}</label>
                <input required className="w-full px-3 py-2 border rounded-xl text-sm" value={providerForm.address} onChange={e => setProviderForm({ ...providerForm, address: e.target.value })} />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-gray-600 mb-1">GPS Latitude *</label>
                  <input type="number" step="any" required className="w-full px-3 py-2 border rounded-xl text-sm font-mono" value={providerForm.latitude} onChange={e => setProviderForm({ ...providerForm, latitude: parseFloat(e.target.value) || 0 })} />
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-600 mb-1">GPS Longitude *</label>
                  <input type="number" step="any" required className="w-full px-3 py-2 border rounded-xl text-sm font-mono" value={providerForm.longitude} onChange={e => setProviderForm({ ...providerForm, longitude: parseFloat(e.target.value) || 0 })} />
                </div>
              </div>

              <div className="flex items-center gap-6 pt-2">
                <label className="flex items-center gap-2 cursor-pointer text-sm font-bold text-red-700">
                  <input type="checkbox" checked={providerForm.is_emergency} onChange={e => setProviderForm({ ...providerForm, is_emergency: e.target.checked })} />
                  {lang === 'ar' ? 'قسم طوارئ 24 ساعة' : '24/7 Emergency Department'}
                </label>
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-gray-100">
                <button type="button" onClick={() => setProviderModalOpen(false)} className="px-4 py-2 border rounded-xl text-sm font-bold">{t(lang, 'admin_btn_cancel')}</button>
                <button type="submit" className="px-5 py-2 bg-teal-800 text-white rounded-xl text-sm font-bold shadow-sm">{t(lang, 'admin_btn_save')}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ── MODAL: Specialty Form ───────────────────────────────── */}
      {specialtyModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-gray-900 rounded-3xl max-w-md w-full p-6 shadow-2xl">
            <h3 className="font-bold text-lg text-gray-900 mb-4 pb-2 border-b">
              {editingSpecialtyId ? (lang === 'ar' ? 'تعديل التخصص' : 'Edit Specialty') : (lang === 'ar' ? 'إضافة تخصص جديد' : 'Add Specialty')}
            </h3>
            <form onSubmit={handleSaveSpecialty} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'الاسم بالإنجليزية *' : 'English Name *'}</label>
                <input required className="w-full px-3 py-2 border rounded-xl text-sm" value={specialtyForm.name_en} onChange={e => setSpecialtyForm({ ...specialtyForm, name_en: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'الاسم بالعربية *' : 'Arabic Name *'}</label>
                <input required className="w-full px-3 py-2 border rounded-xl text-sm" value={specialtyForm.name_ar} onChange={e => setSpecialtyForm({ ...specialtyForm, name_ar: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'الوصف' : 'Description'}</label>
                <textarea className="w-full px-3 py-2 border rounded-xl text-sm" rows={3} value={specialtyForm.description} onChange={e => setSpecialtyForm({ ...specialtyForm, description: e.target.value })} />
              </div>
              <div className="flex justify-end gap-3 pt-3 border-t">
                <button type="button" onClick={() => setSpecialtyModalOpen(false)} className="px-4 py-2 border rounded-xl text-sm">{t(lang, 'admin_btn_cancel')}</button>
                <button type="submit" className="px-5 py-2 bg-teal-800 text-white rounded-xl text-sm font-bold">{t(lang, 'admin_btn_save')}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ── MODAL: Symptom Form ─────────────────────────────────── */}
      {symptomModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-gray-900 rounded-3xl max-w-md w-full p-6 shadow-2xl">
            <h3 className="font-bold text-lg text-gray-900 mb-4 pb-2 border-b">
              {editingSymptomId
                ? (lang === 'ar' ? 'تعديل العنصر' : 'Edit Item')
                : (lang === 'ar' ? 'إضافة عرض أو حالة' : 'Add Symptom/Condition')}
            </h3>
            <form onSubmit={handleSaveSymptom} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'المعرّف الإنجليزي *' : 'Canonical Token (EN) *'}</label>
                <input required className="w-full px-3 py-2 border rounded-xl text-sm font-mono" value={symptomForm.name_en} onChange={e => setSymptomForm({ ...symptomForm, name_en: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'الاسم بالعربية *' : 'Arabic Name *'}</label>
                <input required className="w-full px-3 py-2 border rounded-xl text-sm" value={symptomForm.name_ar} onChange={e => setSymptomForm({ ...symptomForm, name_ar: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'الفئة' : 'Category'}</label>
                <select className="w-full px-3 py-2 border rounded-xl text-sm" value={symptomForm.category} onChange={e => setSymptomForm({ ...symptomForm, category: e.target.value as 'symptom' | 'condition' })}>
                  <option value="symptom">{lang === 'ar' ? 'عرض' : 'Symptom'}</option>
                  <option value="condition">{lang === 'ar' ? 'حالة مرضية' : 'Condition'}</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold text-gray-600 mb-1">{lang === 'ar' ? 'التخصص المرتبط' : 'Related Specialty'}</label>
                <input className="w-full px-3 py-2 border rounded-xl text-sm" value={symptomForm.related_specialty} onChange={e => setSymptomForm({ ...symptomForm, related_specialty: e.target.value })} />
              </div>
              <div className="flex justify-end gap-3 pt-3 border-t">
                <button type="button" onClick={() => setSymptomModalOpen(false)} className="px-4 py-2 border rounded-xl text-sm">{t(lang, 'admin_btn_cancel')}</button>
                <button type="submit" className="px-5 py-2 bg-teal-800 text-white rounded-xl text-sm font-bold">{t(lang, 'admin_btn_save')}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
