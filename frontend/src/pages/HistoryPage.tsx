import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { t } from '../i18n';
import { getAssessments } from '../api/client';
import type { AssessmentOut } from '../types';
import { useNavigate } from 'react-router-dom';
import { History, CheckCircle, Activity, Building2 } from 'lucide-react';
import { translateSpecialty } from '../utils/clinicalTranslations';

export default function HistoryPage() {
  const { lang } = useApp();
  const isRtl = lang === 'ar';
  const navigate = useNavigate();
  const [assessments, setAssessments] = useState<AssessmentOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getAssessments()
      .then(data => setAssessments(data.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())))
      .catch(e => setError((e as Error).message))
      .finally(() => setLoading(false));
  }, []);

  const urgencyClass = (u?: string) => u === 'Emergency' ? 'badge-emergency' : u === 'Important' ? 'badge-important' : 'badge-normal';
  const urgencyLabel = (u?: string) => {
    if (!u) return '';
    if (lang === 'ar') {
      if (u === 'Emergency') return t(lang, 'urgency_Emergency');
      if (u === 'Important') return t(lang, 'urgency_Important');
      if (u === 'Normal') return t(lang, 'urgency_Normal');
    }
    return u;
  };

  return (
    <div className="history-page space-y-4" dir={isRtl ? 'rtl' : 'ltr'}>
      <div className="pb-3 border-b border-slate-200/90 flex items-center justify-between">
        <h2 className="page-title m-0"><History size={20} className="text-teal-700" /> {t(lang, 'history_title')}</h2>
        <span className="font-mono text-xs text-slate-400">
          {assessments.length} {lang === 'ar' ? 'سجلات' : 'records'}
        </span>
      </div>

      {loading && <p className="text-sm text-slate-500">{lang === 'ar' ? 'جاري التحميل...' : 'Loading...'}</p>}
      {error && <div className="error-box">{error}</div>}
      {!loading && !assessments.length && <p className="text-sm text-slate-500">{t(lang, 'no_history')}</p>}

      <div className="history-list">
        {assessments.map(a => (
          <div
            key={a.id}
            className="history-card cursor-pointer"
            onClick={() => navigate(`/patient?assessment=${a.id}`)}
          >
            <div className="history-card-header">
              <div className="history-badges">
                {a.urgency && <span className={`urgency-badge ${urgencyClass(a.urgency)}`}>{urgencyLabel(a.urgency)}</span>}
                {a.status && (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-slate-100 text-slate-700 border border-slate-200">
                    <CheckCircle size={11} className="text-emerald-600" /> {a.status === 'success' ? t(lang, 'reviewed_badge') : a.status}
                  </span>
                )}
              </div>
              <span className="history-date">{new Date(a.created_at).toLocaleDateString(lang === 'ar' ? 'ar-EG' : 'en-US')}</span>
            </div>
            <p className="history-text">{a.raw_text.slice(0, 120)}{a.raw_text.length > 120 ? '...' : ''}</p>
            {(a.top1_name_ar || a.top1_disease) && (
              <p className="history-diagnosis flex items-center gap-1.5">
                <Activity size={13} className="text-teal-700 shrink-0" />
                <span>{lang === 'ar' ? (a.top1_name_ar || a.top1_disease) : (a.top1_disease || a.top1_name_ar)}</span>
              </p>
            )}
            {a.specialty_display && (
              <p className="history-specialty flex items-center gap-1.5">
                <Building2 size={12} className="shrink-0" />
                <span>{translateSpecialty(a.specialty_display, lang)}</span>
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
