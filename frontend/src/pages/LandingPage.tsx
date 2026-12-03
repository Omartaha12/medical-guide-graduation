import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { t } from '../i18n';
import {
  Activity, ShieldCheck, LogIn, UserPlus, Lock, Mail, User,
  ArrowRight, ArrowLeft, FileText, MapPin, Stethoscope
} from 'lucide-react';
import { register } from '../api/client';

const QUICK_SYMPTOMS = [
  { labelAr: 'حموضة وارتجاع بالمعدة', labelEn: 'Gastric reflux & heartburn', text: 'عندي حموضة شديدة وحرقان في المعدة وارتجاع بعد الأكل' },
  { labelAr: 'كحة مستمرة وضيق تنفس', labelEn: 'Persistent cough & dyspnea', text: 'عندي كحة شديدة وبلغم وضيق تنفس مع سخونية خفيفة' },
  { labelAr: 'صداع ودوخة', labelEn: 'Headache & dizziness', text: 'حاسس بصداع ودوخة خفيفة من الصبح' },
  { labelAr: 'ألم ضاغط بالصدر (طوارئ)', labelEn: 'Severe chest pain (Emergency)', text: 'ألم ضاغط وشديد في الصدر بيمتد للذراع الأيسر مع عرق غزير وضيق تنفس' },
];

export default function LandingPage() {
  const { lang, doLoginDemo, doLogin, isLoading, error, clearError, user } = useApp();
  const navigate = useNavigate();
  const isRtl = lang === 'ar';

  const [quickText, setQuickText] = useState('');
  const [tab, setTab] = useState<'demo' | 'login' | 'register'>('demo');
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [regName, setRegName] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [regPassword, setRegPassword] = useState('');
  const [regError, setRegError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      if (user.role === 'admin') navigate('/admin');
      else navigate('/patient');
    }
  }, [user, navigate]);

  const handleQuickTriageStart = async (e: React.FormEvent) => {
    e.preventDefault();
    const payloadText = quickText.trim();
    if (!user) {
      await doLoginDemo('patient');
    }
    navigate('/patient', { state: payloadText ? { initialText: payloadText } : undefined });
  };

  const handleDemoPatient = async () => {
    await doLoginDemo('patient');
    if (!error) navigate('/patient');
  };

  const handleDemoAdmin = async () => {
    await doLoginDemo('admin');
    if (!error) navigate('/admin');
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    clearError();
    await doLogin(loginEmail, loginPassword);
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setRegError(null);
    try {
      await register({ full_name: regName, email: regEmail, password: regPassword });
      await doLogin(regEmail, regPassword);
    } catch (err: unknown) {
      setRegError((err as Error).message);
    }
  };

  const quickOpenRoute = async (route: string) => {
    if (!user) {
      await doLoginDemo('patient');
    }
    navigate(route);
  };

  return (
    <div className="py-4 sm:py-6" dir={isRtl ? 'rtl' : 'ltr'}>
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Direct Clinical Intake Workspace (Above-the-Fold Utility) */}
        <section className="lg:col-span-7 bg-white border border-slate-200/90 rounded-xl p-5 sm:p-7 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-slate-100">
            <div className="inline-flex items-center gap-2 text-xs font-mono font-semibold text-teal-800 bg-teal-50 px-2.5 py-1 rounded border border-teal-200/80">
              <Activity size={13} />
              <span>{lang === 'ar' ? 'نظام دعم القرار السريري' : 'CLINICAL TRIAGE & DECISION SUPPORT'}</span>
            </div>
            <span className="text-[11px] font-mono text-slate-400">
              {lang === 'ar' ? 'طنطا · شبين الكوم · القاهرة' : 'Tanta · Shebin El-Kom · Cairo'}
            </span>
          </div>

          <div className="space-y-2">
            <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight leading-snug">
              {lang === 'ar'
                ? 'صف أعراضك مباشرةً للفرز السريري وتوجيه التخصص'
                : 'Describe Symptoms for Calibrated Clinical Triage'}
            </h1>
            <p className="text-sm text-slate-600 leading-relaxed">
              {lang === 'ar'
                ? 'تحليل فوري للشكوى بالعامية المصرية أو العربية الفصحى، تقييم مستوى الأولوية، وترشيح أقرب العيادات والمستشفيات.'
                : 'Instant Egyptian Arabic & English symptom intake, urgency stratification, and GPS-matched clinics and hospitals.'}
            </p>
          </div>

          {/* Interactive Symptom Quick-Start Form */}
          <form onSubmit={handleQuickTriageStart} className="space-y-3.5">
            <div className="space-y-2">
              <span className="text-[11.5px] font-semibold text-slate-500 block">
                {lang === 'ar' ? 'أمثلة سريعة بالأعراض:' : 'Quick Clinical Presets:'}
              </span>
              <div className="flex flex-wrap gap-1.5">
                {QUICK_SYMPTOMS.map((item, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setQuickText(item.text)}
                    className={`px-2.5 py-1 rounded-md text-xs font-medium border transition cursor-pointer ${
                      quickText === item.text
                        ? 'bg-teal-50 border-teal-600 text-teal-900 font-semibold'
                        : 'bg-slate-50 border-slate-200 text-slate-700 hover:border-teal-500 hover:bg-white'
                    }`}
                  >
                    {lang === 'ar' ? item.labelAr : item.labelEn}
                  </button>
                ))}
              </div>
            </div>

            <textarea
              value={quickText}
              onChange={e => setQuickText(e.target.value)}
              rows={4}
              placeholder={
                lang === 'ar'
                  ? 'اكتب الأعراض بالتفصيل (مثال: وجع في فم المعدة وحرقان بعد الأكل منذ يومين)...'
                  : 'Describe symptoms, duration, and severity (Arabic or English)...'
              }
              className="w-full p-3.5 rounded-lg border border-slate-300 focus:border-teal-700 focus:ring-2 focus:ring-teal-700/15 outline-none text-sm text-slate-900 bg-slate-50/40 focus:bg-white transition resize-y leading-relaxed"
            />

            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5">
              <button
                type="submit"
                disabled={isLoading}
                className="flex-1 inline-flex items-center justify-center gap-2 px-5 py-2.5 bg-teal-700 hover:bg-teal-800 text-white rounded-md text-sm font-semibold transition cursor-pointer disabled:opacity-50"
              >
                <span>
                  {isLoading
                    ? t(lang, 'logging_in')
                    : lang === 'ar'
                    ? 'بدء التقييم الطبي الآن'
                    : 'Start Clinical Triage'}
                </span>
                {isRtl ? <ArrowLeft size={15} /> : <ArrowRight size={15} />}
              </button>
            </div>
          </form>

          {/* Direct Clinical Workspace Modules */}
          <div className="pt-4 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <button
              type="button"
              onClick={() => quickOpenRoute('/images')}
              className="p-3 rounded-lg border border-slate-200 bg-slate-50/60 hover:bg-white hover:border-teal-600 text-start transition cursor-pointer flex items-start gap-2.5"
            >
              <FileText size={16} className="text-teal-700 shrink-0 mt-0.5" />
              <div>
                <div className="text-xs font-bold text-slate-900">
                  {lang === 'ar' ? 'الروشتات والتحاليل والأشعة' : 'Imaging, Labs & Rx'}
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  {lang === 'ar' ? 'قراءة الأدوية وأشعة الصدر' : 'Gemini OCR & Chest X-Ray'}
                </div>
              </div>
            </button>

            <button
              type="button"
              onClick={() => quickOpenRoute('/providers')}
              className="p-3 rounded-lg border border-slate-200 bg-slate-50/60 hover:bg-white hover:border-teal-600 text-start transition cursor-pointer flex items-start gap-2.5"
            >
              <MapPin size={16} className="text-teal-700 shrink-0 mt-0.5" />
              <div>
                <div className="text-xs font-bold text-slate-900">
                  {lang === 'ar' ? 'دليل الأطباء بطنطا ومصر' : 'Tanta Providers'}
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  {lang === 'ar' ? 'عيادتان خاصتان + مستشفى' : 'GPS Haversine & hours'}
                </div>
              </div>
            </button>

            <button
              type="button"
              onClick={() => quickOpenRoute('/patient')}
              className="p-3 rounded-lg border border-slate-200 bg-slate-50/60 hover:bg-white hover:border-teal-600 text-start transition cursor-pointer flex items-start gap-2.5"
            >
              <Stethoscope size={16} className="text-teal-700 shrink-0 mt-0.5" />
              <div>
                <div className="text-xs font-bold text-slate-900">
                  {lang === 'ar' ? 'الفحص بأجهزة الجسم' : 'System Checklist'}
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  {lang === 'ar' ? 'تحديد السياق والأعراض' : 'Structured clinical intake'}
                </div>
              </div>
            </button>
          </div>
        </section>

        {/* Right: Clinical Portal Access Card */}
        <aside className="lg:col-span-5 bg-white border border-slate-200/90 rounded-xl p-5 sm:p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <h2 className="text-sm font-bold text-slate-900">
              {lang === 'ar' ? 'بوابة الدخول والنظام' : 'Portal Access'}
            </h2>
            <span className="text-[11px] font-mono text-slate-400">
              {lang === 'ar' ? 'دخول موثق · RBAC' : 'JWT · RBAC'}
            </span>
          </div>

          <div className="tab-bar">
            <button type="button" className={`tab-btn${tab === 'demo' ? ' active' : ''}`} onClick={() => setTab('demo')}>
              {lang === 'ar' ? 'دخول سريع' : 'Demo'}
            </button>
            <button type="button" className={`tab-btn${tab === 'login' ? ' active' : ''}`} onClick={() => setTab('login')}>
              {t(lang, 'login')}
            </button>
            <button type="button" className={`tab-btn${tab === 'register' ? ' active' : ''}`} onClick={() => setTab('register')}>
              {t(lang, 'register')}
            </button>
          </div>

          {error && <div className="error-box" role="alert">{error}</div>}

          {tab === 'demo' && (
            <div className="space-y-3">
              <p className="text-xs text-slate-600 leading-relaxed">
                {lang === 'ar'
                  ? 'ابدأ جلسة عمل مباشرة لاستعراض الفرز السريري، تحليل الروشتات، ولوحة الإدارة:'
                  : 'Launch an immediate clinical workspace session for patient triage or admin oversight:'}
              </p>

              <button
                type="button"
                className="w-full py-2.5 px-4 bg-teal-700 hover:bg-teal-800 text-white rounded-md text-sm font-semibold transition cursor-pointer flex items-center justify-center gap-2 disabled:opacity-50"
                onClick={handleDemoPatient}
                disabled={isLoading}
              >
                <User size={15} />
                <span>{isLoading ? t(lang, 'logging_in') : t(lang, 'demoPatient')}</span>
              </button>

              <button
                type="button"
                className="w-full py-2.5 px-4 bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 rounded-md text-sm font-semibold transition cursor-pointer flex items-center justify-center gap-2 disabled:opacity-50"
                onClick={handleDemoAdmin}
                disabled={isLoading}
              >
                <ShieldCheck size={15} className="text-teal-700" />
                <span>{isLoading ? t(lang, 'logging_in') : t(lang, 'demoAdmin')}</span>
              </button>

              <div className="pt-2 border-t border-slate-100 text-[11.5px] text-slate-500 flex items-center justify-between font-mono">
                <span>{lang === 'ar' ? 'النموذج المعاير: MultinomialNB' : 'Model: MultinomialNB'}</span>
                <span>{lang === 'ar' ? '55 تصنيف مرضي' : '55 Diseases'}</span>
              </div>
            </div>
          )}

          {tab === 'login' && (
            <form className="auth-form" onSubmit={handleLogin}>
              <label className="form-label"><Mail size={13} /> {t(lang, 'email')}</label>
              <input className="form-input" type="email" value={loginEmail} onChange={e => setLoginEmail(e.target.value)} required placeholder="example@email.com" dir="ltr" />
              <label className="form-label"><Lock size={13} /> {t(lang, 'password')}</label>
              <input className="form-input" type="password" value={loginPassword} onChange={e => setLoginPassword(e.target.value)} required placeholder="••••••" dir="ltr" />
              <button className="btn-primary mt-1" type="submit" disabled={isLoading}>
                <LogIn size={15} /> {isLoading ? t(lang, 'logging_in') : t(lang, 'login')}
              </button>
            </form>
          )}

          {tab === 'register' && (
            <form className="auth-form" onSubmit={handleRegister}>
              {regError && <div className="error-box">{regError}</div>}
              <label className="form-label"><User size={13} /> {t(lang, 'fullName')}</label>
              <input className="form-input" value={regName} onChange={e => setRegName(e.target.value)} required placeholder={lang === 'ar' ? 'الاسم الكامل' : 'Full name'} />
              <label className="form-label"><Mail size={13} /> {t(lang, 'email')}</label>
              <input className="form-input" type="email" value={regEmail} onChange={e => setRegEmail(e.target.value)} required dir="ltr" />
              <label className="form-label"><Lock size={13} /> {t(lang, 'password')}</label>
              <input className="form-input" type="password" value={regPassword} onChange={e => setRegPassword(e.target.value)} required minLength={6} dir="ltr" />
              <button className="btn-primary mt-1" type="submit" disabled={isLoading}>
                <UserPlus size={15} /> {isLoading ? t(lang, 'logging_in') : t(lang, 'register')}
              </button>
            </form>
          )}
        </aside>
      </div>
    </div>
  );
}
