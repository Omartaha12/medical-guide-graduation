import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { t } from '../i18n';
import { imageService } from '../api/client';
import type { ImageUploadResponse, ImageAnalysisOut } from '../types';
import { translateDosageForm, translateDosageInstruction } from '../utils/clinicalTranslations';
import {
  UploadCloud, FileText, CheckCircle2, AlertTriangle, AlertCircle,
  Pill, Activity, Layers, ShieldAlert, RefreshCw,
  Stethoscope, ArrowRight, ArrowLeft, ChevronDown, ChevronUp,
  FileSpreadsheet, Clock, Eye, Edit3, Check, X, RotateCcw
} from 'lucide-react';

type HealthStatusCategory = 'all_normal' | 'needs_followup' | 'abnormal' | 'prescription_read' | 'chest_xray_screened';
type RadiologyViewMode = 'gradcam' | 'original' | 'split';

/** Parses a reference range string (e.g. "4.0 - 5.6" or "< 200") to evaluate edited lab values client-side. */
function evaluateEditedLabStatus(
  numVal: number,
  item: Record<string, any>
): 'LOW' | 'NORMAL' | 'HIGH' {
  let low: number | null = typeof item.reference_low === 'number' ? item.reference_low : null;
  let high: number | null = typeof item.reference_high === 'number' ? item.reference_high : null;

  if ((low === null || high === null) && typeof item.reference_range === 'string') {
    const rangeMatch = item.reference_range.match(/([0-9]+(?:\.[0-9]+)?)\s*[-–]\s*([0-9]+(?:\.[0-9]+)?)/);
    if (rangeMatch) {
      low = parseFloat(rangeMatch[1]);
      high = parseFloat(rangeMatch[2]);
    } else {
      const ltMatch = item.reference_range.match(/<\s*([0-9]+(?:\.[0-9]+)?)/);
      const gtMatch = item.reference_range.match(/>\s*([0-9]+(?:\.[0-9]+)?)/);
      if (ltMatch) high = parseFloat(ltMatch[1]);
      if (gtMatch) low = parseFloat(gtMatch[1]);
    }
  }

  if (low !== null && numVal < low) return 'LOW';
  if (high !== null && numVal > high) return 'HIGH';
  return 'NORMAL';
}

export default function ImageAnalysisPage() {
  const { lang } = useApp();
  const navigate = useNavigate();
  const isRtl = lang === 'ar';

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingSample, setLoadingSample] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] = useState<ImageUploadResponse | null>(null);
  const [showRawText, setShowRawText] = useState(false);
  const [pastAnalyses, setPastAnalyses] = useState<ImageAnalysisOut[]>([]);
  const [showHistory, setShowHistory] = useState(false);

  // Split-pane Radiology Viewer state
  const [radiologyView, setRadiologyView] = useState<RadiologyViewMode>('gradcam');

  // Inline Lab Report Value Editing state
  const [editedLabs, setEditedLabs] = useState<Record<number, { value: string; status: string }>>({});
  const [editingRowIdx, setEditingRowIdx] = useState<number | null>(null);
  const [editDraftValue, setEditDraftValue] = useState<string>('');

  const loadPastAnalyses = async () => {
    try {
      const records = await imageService.listAnalyses();
      setPastAnalyses(records);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadPastAnalyses();
  }, []);

  const clearInlineEdits = () => {
    setEditedLabs({});
    setEditingRowIdx(null);
    setEditDraftValue('');
  };

  const handleFileChange = (file: File) => {
    setError(null);
    const validExts = ['jpg', 'jpeg', 'png', 'webp', 'bmp', 'tiff'];
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!ext || !validExts.includes(ext)) {
      setError(
        lang === 'ar'
          ? 'صيغة الملف غير مدعومة. يرجى اختيار صورة بصيغة JPG أو PNG أو WEBP.'
          : 'Unsupported file format. Please upload a JPG, PNG, or WEBP image.'
      );
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError(
        lang === 'ar'
          ? 'حجم الملف يتجاوز 10 ميجابايت. يرجى اختيار صورة أصغر.'
          : 'File size exceeds maximum limit of 10MB.'
      );
      return;
    }

    setSelectedFile(file);
    setAnalysisResult(null);
    setShowRawText(false);
    clearInlineEdits();
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileChange(e.dataTransfer.files[0]);
    }
  };

  const handleRunAnalysis = async () => {
    if (!selectedFile) return;
    setLoading(true);
    setError(null);
    clearInlineEdits();
    try {
      const res = await imageService.analyzeImage(selectedFile);
      setAnalysisResult(res);
      setRadiologyView(res.stage2_result?.gradcam_overlay_base64 ? 'gradcam' : 'original');
      loadPastAnalyses();
    } catch (e: unknown) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunSample = async (sampleType: string) => {
    setLoadingSample(sampleType);
    setError(null);
    setAnalysisResult(null);
    setShowRawText(false);
    setSelectedFile(null);
    clearInlineEdits();
    try {
      setPreviewUrl(imageService.getSampleImageUrl(sampleType));
      const res = await imageService.analyzeSampleImage(sampleType);
      setAnalysisResult(res);
      setRadiologyView(res.stage2_result?.gradcam_overlay_base64 ? 'gradcam' : 'original');
      loadPastAnalyses();
    } catch (e: unknown) {
      setError((e as Error).message);
    } finally {
      setLoadingSample(null);
    }
  };

  const resetAll = () => {
    setSelectedFile(null);
    setPreviewUrl(null);
    setAnalysisResult(null);
    setError(null);
    setLoadingSample(null);
    setShowRawText(false);
    clearInlineEdits();
  };

  const getAnalytes = () => {
    if (!analysisResult?.stage2_result) return [];
    const base = (
      analysisResult.stage2_result.analytes ||
      analysisResult.stage2_result.detected_tests ||
      analysisResult.stage2_result.lab_values ||
      []
    );
    return base.map((item: any, idx: number) => {
      if (editedLabs[idx]) {
        return {
          ...item,
          value: editedLabs[idx].value,
          status: editedLabs[idx].status,
          _edited: true,
        };
      }
      return item;
    });
  };

  const getMedications = () => {
    if (!analysisResult?.stage2_result) return [];
    return (
      analysisResult.stage2_result.medications ||
      analysisResult.stage2_result.detected_medications ||
      []
    );
  };

  const getOcrLines = (): string[] => {
    const s2: any = analysisResult?.stage2_result || {};
    if (Array.isArray(s2.raw_text) && s2.raw_text.length > 0) return s2.raw_text;
    if (Array.isArray(s2.ocr_lines) && s2.ocr_lines.length > 0) return s2.ocr_lines;
    const rawStr = analysisResult?.extracted_text || s2.extracted_text || '';
    return rawStr ? rawStr.split(/\r?\n/).map((l: string) => l.trim()).filter(Boolean) : [];
  };

  const handleSaveLabEdit = (idx: number, item: any) => {
    const parsed = parseFloat(editDraftValue.trim());
    if (Number.isNaN(parsed)) {
      setEditingRowIdx(null);
      return;
    }
    const updatedStatus = evaluateEditedLabStatus(parsed, item);
    setEditedLabs(prev => ({
      ...prev,
      [idx]: { value: String(parsed), status: updatedStatus }
    }));
    setEditingRowIdx(null);
  };

  const getDocumentTitle = () => {
    const mod = analysisResult?.modality;
    const s2 = analysisResult?.stage2_result || {};
    if (mod === 'Lab_Report') return lang === 'ar' ? 'تقرير تحاليل مختبرية' : 'Blood Laboratory Report';
    if (mod === 'Prescription') return lang === 'ar' ? 'روشتة علاجية دوائية' : 'Medical Prescription';
    if (mod === 'Medical_Scan') {
      if (s2.status === 'not_available' && s2.detected_scan_category) {
        return lang === 'ar' ? (s2.detected_scan_category_ar || s2.detected_scan_category) : s2.detected_scan_category;
      }
      return lang === 'ar' ? 'أشعة صدر تصويرية (Chest X-Ray)' : 'Chest X-Ray Radiograph';
    }
    return lang === 'ar' ? 'مستند طبي' : 'Medical Document';
  };

  const getSpecialtyDetails = () => {
    const s2Specialty = analysisResult?.stage2_result?.suggested_specialty;
    const mod = analysisResult?.modality;
    const specialty = s2Specialty || (mod === 'Medical_Scan' ? 'Pulmonology' : 'Internal Medicine');
    return {
      specialty,
      titleAr: specialty === 'Pulmonology & ENT' ? 'دكتور أمراض صدرية وجهاز تنفسي / أنف وأذن وحنجرة' :
               specialty === 'ENT' ? 'دكتور أنف وأذن وحنجرة' :
               specialty === 'Cardiology' ? 'دكتور أمراض القلب والأوعية الدموية' :
               specialty === 'Gastroenterology' ? 'دكتور باطنة وجهاز هضمي' :
               specialty === 'Endocrinology & Diabetes' ? 'دكتور غدد صماء وسكر' :
               specialty === 'Dermatology' ? 'دكتور أمراض جلدية وتجميل' :
               specialty === 'Pulmonology' ? 'دكتور أمراض صدرية وتنفسية' :
               specialty === 'Neurology' ? 'دكتور أمراض المخ والأعصاب' :
               specialty === 'Orthopedics' ? 'دكتور جراحة العظام' :
               specialty === 'Ophthalmology' ? 'دكتور طب وجراحة العيون' :
               specialty === 'Urology' ? 'دكتور مسالك بولية' :
               specialty === 'Psychiatry' ? 'دكتور طب نفسي' :
               specialty === 'Nephrology' ? 'دكتور أمراض كلى' : 'دكتور أمراض باطنة عامة',
      titleEn: `${specialty} Specialist`
    };
  };

  const getOverallStatus = (): {
    category: HealthStatusCategory;
    title: string;
    description: string;
    badgeBg: string;
    borderClass: string;
    icon: React.ReactNode;
  } => {
    const mod = analysisResult?.modality;
    const s2 = analysisResult?.stage2_result || {};

    const isScreenedScan = mod === 'Medical_Scan' && (
      s2.status === 'screened_chest_xray' ||
      s2.status === 'screened_brain_mri' ||
      s2.status === 'screened_bone_xray'
    );
    if (isScreenedScan) {
      const hasSignals = Array.isArray(s2.detected_indicators) && s2.detected_indicators.length > 0;
      const scanTitles: Record<string, { ar: string; en: string; cleanAr: string; cleanEn: string }> = {
        screened_chest_xray: {
          ar: 'مؤشرات إشعاعية تستدعي تقييم استشاري الأشعة والصدر',
          en: 'Chest X-Ray Screening Indicators Flagged',
          cleanAr: 'فحص أشعة الصدر الاسترشادي (لا توجد عتامة حادة ظاهرة)',
          cleanEn: 'Chest X-Ray Screened (No Acute Opacity Flagged)',
        },
        screened_brain_mri: {
          ar: 'مؤشرات تباين في الرنين تستدعي تقييم استشاري المخ والأعصاب',
          en: 'Brain MRI Structural Contrast Indicators Flagged',
          cleanAr: 'فحص الرنين المغناطيسي المبدئي (تباين هيكلي منخفض)',
          cleanEn: 'Brain MRI Screened (No Marked Asymmetry Flagged)',
        },
        screened_bone_xray: {
          ar: 'مؤشرات قشرية أو عظمية تستدعي تقييم استشاري العظام',
          en: 'Bone X-Ray Cortical/Density Indicators Flagged',
          cleanAr: 'فحص أشعة العظام المبدئي (لا توجد علامة قشرية حادة ظاهرة)',
          cleanEn: 'Bone X-Ray Screened (Orthopedic Review Advised)',
        },
      };
      const titles = scanTitles[s2.status] || scanTitles.screened_chest_xray;
      return {
        category: hasSignals ? 'needs_followup' : 'chest_xray_screened',
        title: lang === 'ar' ? (hasSignals ? titles.ar : titles.cleanAr) : (hasSignals ? titles.en : titles.cleanEn),
        description: lang === 'ar'
          ? (s2.screening_summary_ar || 'فحص إشعاعي استرشادي — يتطلب مراجعة استشاري الأشعة.')
          : (s2.screening_summary_en || 'Automated radiology screening completed — formal radiologist review mandatory.'),
        badgeBg: hasSignals ? 'bg-amber-50 text-amber-900 border-amber-200' : 'bg-teal-50 text-teal-800 border-teal-200',
        borderClass: hasSignals ? 'border-s-4 border-s-amber-600 border-slate-200/90' : 'border-s-4 border-s-teal-700 border-slate-200/90',
        icon: hasSignals ? <AlertCircle size={18} className="text-amber-600 shrink-0" /> : <Activity size={18} className="text-teal-700 shrink-0" />
      };
    }

    if (mod === 'Medical_Scan' || s2.status === 'not_available') {
      const detectedSub = lang === 'ar' ? s2.detected_scan_category_ar : s2.detected_scan_category;
      return {
        category: 'needs_followup',
        title: lang === 'ar'
          ? (detectedSub ? `أشعة غير مدعومة آلياً (${detectedSub})` : 'الفحص الآلي غير متاح لصور الأشعة غير الصدرية والجلد')
          : (detectedSub ? `Unsupported Scan Type (${detectedSub})` : 'Automated Scan Analysis Not Available'),
        description: lang === 'ar'
          ? (s2.message || 'لضمان سلامة المرضى، الفحوصات التصويرية والجلدية تتطلب فحصاً مباشراً من طبيب أخصائي أو استشاري أشعة.')
          : (s2.message_en || 'For patient safety, imaging scans and skin lesions require direct examination by a licensed specialist.'),
        badgeBg: 'bg-amber-50 text-amber-900 border-amber-200',
        borderClass: 'border-s-4 border-s-amber-600 border-slate-200/90',
        icon: <AlertCircle size={18} className="text-amber-600 shrink-0" />
      };
    }

    if (mod === 'Lab_Report') {
      const analytes = getAnalytes();
      const abnormalTests = analytes.filter((a: any) => (a.status || '').toUpperCase() !== 'NORMAL');
      if (analytes.length === 0) {
        return {
          category: 'needs_followup',
          title: lang === 'ar' ? 'تعذر مطابقة فحوصات مخبرية من الصورة' : 'No Matching Laboratory Analytes Found',
          description: lang === 'ar'
            ? 'يرجى التأكد من وضوح التقرير وإضاءته الجيدة، أو مراجعة الطبيب المختص.'
            : 'Please ensure high report clarity and consult your physician directly.',
          badgeBg: 'bg-amber-50 text-amber-900 border-amber-200',
          borderClass: 'border-s-4 border-s-amber-600 border-slate-200/90',
          icon: <AlertTriangle size={18} className="text-amber-600 shrink-0" />
        };
      }
      if (abnormalTests.length === 0) {
        return {
          category: 'all_normal',
          title: lang === 'ar' ? 'جميع التحاليل المستخرجة ضمن المعدل المرجعي' : 'All Extracted Analytes Within Reference Range',
          description: lang === 'ar'
            ? `تم فحص ${analytes.length} تحاليل وجميعها تقع داخل النطاق المرجعي.`
            : `All ${analytes.length} evaluated tests fall within standard reference intervals.`,
          badgeBg: 'bg-emerald-50 text-emerald-800 border-emerald-200',
          borderClass: 'border-s-4 border-s-emerald-600 border-slate-200/90',
          icon: <CheckCircle2 size={18} className="text-emerald-600 shrink-0" />
        };
      }
      return {
        category: 'abnormal',
        title: lang === 'ar'
          ? `تم رصد ${abnormalTests.length} مؤشرات خارج النطاق المرجعي`
          : `${abnormalTests.length} Readings Outside Reference Range`,
        description: lang === 'ar'
          ? `مطلوب مراجعة طبية لقيم: ${abnormalTests.map((a: any) => a.name_ar || a.name).join('، ')}.`
          : `Clinician review suggested for: ${abnormalTests.map((a: any) => a.name).join(', ')}.`,
        badgeBg: 'bg-red-50 text-red-800 border-red-200',
        borderClass: 'border-s-4 border-s-red-600 border-slate-200/90',
        icon: <AlertCircle size={18} className="text-red-600 shrink-0" />
      };
    }

    if (mod === 'Prescription') {
      const meds = getMedications();
      const ocrOk = s2.ocr_status === 'success' || meds.length > 0;
      return {
        category: ocrOk ? 'prescription_read' : 'needs_followup',
        title: meds.length > 0
          ? (lang === 'ar' ? `تم استخراج ${meds.length} أدوية من الروشتة` : `${meds.length} Medications Extracted`)
          : ocrOk
          ? (lang === 'ar' ? 'تم استخراج النص — يرجى التحقق مع الصيدلي' : 'Prescription Text Extracted — Pharmacist Review Required')
          : (lang === 'ar' ? 'لم تتضح كتابة الروشتة بشكل كافٍ' : 'Handwriting / Scan Too Unclear'),
        description: meds.length > 0
          ? (lang === 'ar'
              ? 'يرجى مراجعة الأسماء التجارية والمادة الفعالة والجرعات مع الصيدلي المعتمد قبل الصرف.'
              : 'Verify commercial names, active ingredients, and dosages with your pharmacist before dispensing.')
          : (lang === 'ar'
              ? 'راجع النص المقروء أدناه أو أعد رفع صورة بإضاءة أوضح.'
              : 'Inspect raw OCR text below or upload a clearer photo.'),
        badgeBg: ocrOk ? 'bg-teal-50 text-teal-800 border-teal-200' : 'bg-amber-50 text-amber-900 border-amber-200',
        borderClass: ocrOk ? 'border-s-4 border-s-teal-700 border-slate-200/90' : 'border-s-4 border-s-amber-600 border-slate-200/90',
        icon: ocrOk ? <CheckCircle2 size={18} className="text-teal-700 shrink-0" /> : <AlertCircle size={18} className="text-amber-600 shrink-0" />
      };
    }

    return {
      category: 'all_normal',
      title: lang === 'ar' ? 'اكتملت قراءة المستند' : 'Completed Successfully',
      description: lang === 'ar' ? 'تمت قراءة البيانات بنجاح.' : 'Data processed successfully.',
      badgeBg: 'bg-teal-50 text-teal-800 border-teal-200',
      borderClass: 'border-s-4 border-s-teal-700 border-slate-200/90',
      icon: <CheckCircle2 size={18} className="text-teal-700 shrink-0" />
    };
  };

  const statusInfo = analysisResult ? getOverallStatus() : null;
  const specialtyInfo = getSpecialtyDetails();
  const isScreenedChestXRay =
    analysisResult?.modality === 'Medical_Scan' &&
    ['screened_chest_xray', 'screened_brain_mri', 'screened_bone_xray'].includes(
      analysisResult.stage2_result?.status || ''
    );
  const gradcamUrl = analysisResult?.stage2_result?.gradcam_overlay_base64 as string | undefined;

  return (
    <div className="max-w-7xl mx-auto space-y-5" dir={isRtl ? 'rtl' : 'ltr'}>
      {/* ── Top Workspace Header ─────────────────────────────── */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-200/90">
        <div>
          <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-teal-700">
            {lang === 'ar'
              ? 'وحدة فحص الأشعة والتحاليل والروشتات'
              : 'DIAGNOSTIC IMAGING, LABS & RX WORKBENCH'}
          </span>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
            {t(lang, 'image_analysis_title')}
          </h1>
        </div>

        {analysisResult && (
          <button
            type="button"
            onClick={resetAll}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-md border border-slate-300 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-800 transition cursor-pointer"
          >
            <RotateCcw size={13} className="text-teal-700" />
            <span>{lang === 'ar' ? 'فحص جديد' : 'New Document'}</span>
          </button>
        )}
      </div>

      {/* ── 2-COLUMN CLINICAL SPLIT-PANE WORKSPACE ────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* LEFT PANE (5 cols): Visual Inspection, Dark Radiology Lightbox & Upload Controls */}
        <section className="lg:col-span-5 space-y-4">
          {/* Active Viewer Lightbox when image/result is present */}
          {(previewUrl || gradcamUrl) && (
            <div className={`rounded-xl border overflow-hidden ${isScreenedChestXRay ? 'bg-slate-950 border-slate-800 text-slate-100' : 'bg-white border-slate-200/90 text-slate-900'}`}>
              <div className={`px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 border-b ${isScreenedChestXRay ? 'border-slate-800 bg-slate-900/80' : 'border-slate-100 bg-slate-50/70'}`}>
                <span className="text-xs font-semibold flex items-center gap-1.5">
                  <Eye size={13} className={isScreenedChestXRay ? 'text-teal-400' : 'text-teal-700'} />
                  <span>
                    {isScreenedChestXRay
                      ? (lang === 'ar' ? 'عارض الأشعة السينية (Lightbox)' : 'Radiology Lightbox')
                      : (lang === 'ar' ? 'معاينة المستند الطبي' : 'Document Inspection')}
                  </span>
                </span>

                {/* Interactive Original vs Grad-CAM Toggle for Screened Chest X-Ray */}
                {isScreenedChestXRay && gradcamUrl ? (
                  <div className="inline-flex rounded-md bg-slate-900 border border-slate-700 p-0.5 text-[11px] font-mono">
                    <button
                      type="button"
                      onClick={() => setRadiologyView('gradcam')}
                      className={`px-2 py-0.5 rounded cursor-pointer transition ${
                        radiologyView === 'gradcam' ? 'bg-teal-600 text-white' : 'text-slate-300 hover:text-white'
                      }`}
                    >
                      Grad-CAM
                    </button>
                    <button
                      type="button"
                      onClick={() => setRadiologyView('original')}
                      className={`px-2 py-0.5 rounded cursor-pointer transition ${
                        radiologyView === 'original' ? 'bg-teal-600 text-white' : 'text-slate-300 hover:text-white'
                      }`}
                    >
                      {lang === 'ar' ? 'الأصلية' : 'Original'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setRadiologyView('split')}
                      className={`px-2 py-0.5 rounded cursor-pointer transition ${
                        radiologyView === 'split' ? 'bg-teal-600 text-white' : 'text-slate-300 hover:text-white'
                      }`}
                    >
                      {lang === 'ar' ? 'مقارنة' : 'Split'}
                    </button>
                  </div>
                ) : (
                  <span className="font-mono text-[11px] text-slate-400 truncate max-w-[160px]" dir="ltr">
                    {selectedFile?.name || analysisResult?.original_filename || 'preview.png'}
                  </span>
                )}
              </div>

              {/* Lightbox Canvas */}
              <div className={`p-3 ${isScreenedChestXRay ? 'bg-slate-950' : 'bg-slate-100/80'}`}>
                {isScreenedChestXRay && gradcamUrl ? (
                  radiologyView === 'split' ? (
                    <div className="grid grid-cols-2 gap-2">
                      <div className="space-y-1">
                        <span className="font-mono text-[10px] text-slate-400 block text-center">
                          {lang === 'ar' ? 'الصورة الأصلية' : 'ORIGINAL'}
                        </span>
                        <img
                          src={previewUrl || imageService.getSampleImageUrl('medical_scan')}
                          alt="Original Chest Radiograph"
                          className="w-full h-56 object-contain rounded-lg bg-black border border-slate-800"
                        />
                      </div>
                      <div className="space-y-1">
                        <span className="font-mono text-[10px] text-teal-400 block text-center">
                          {lang === 'ar' ? 'خريطة التركيز' : 'GRAD-CAM'} · {analysisResult?.stage2_result?.gradcam_target || (lang === 'ar' ? 'الرئة' : 'Opacity')}
                        </span>
                        <img
                          src={gradcamUrl}
                          alt="Grad-CAM Chest X-Ray Heatmap"
                          className="w-full h-56 object-contain rounded-lg bg-black border border-slate-800"
                        />
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <img
                        src={radiologyView === 'gradcam' ? gradcamUrl : (previewUrl || imageService.getSampleImageUrl('medical_scan'))}
                        alt={radiologyView === 'gradcam' ? 'Chest X-Ray Grad-CAM Overlay' : 'Original Chest X-Ray'}
                        className="w-full max-h-80 object-contain rounded-lg bg-black border border-slate-800"
                      />
                      <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 px-1">
                        <span>
                          {radiologyView === 'gradcam'
                            ? (lang === 'ar' ? 'خريطة التركيز البصري (Grad-CAM)' : 'HEATMAP OVERLAY')
                            : (lang === 'ar' ? 'الأشعة الأصلية' : 'RAW RADIOGRAPH')}
                        </span>
                        <span>
                          {lang === 'ar' ? 'المؤشر:' : 'TARGET:'} {analysisResult?.stage2_result?.gradcam_target || (lang === 'ar' ? 'الصدر' : 'Thorax')}
                        </span>
                      </div>
                    </div>
                  )
                ) : (
                  <img
                    src={previewUrl || ''}
                    alt="Uploaded medical document preview"
                    className="w-full max-h-72 object-contain rounded-lg bg-white border border-slate-200"
                  />
                )}
              </div>
            </div>
          )}

          {/* Upload Dropzone */}
          <div
            onDragOver={e => e.preventDefault()}
            onDrop={handleDrop}
            className="bg-white border border-dashed border-slate-300 hover:border-teal-600 rounded-xl p-5 text-center transition"
          >
            <input
              type="file"
              accept="image/*"
              id="file-upload"
              className="hidden"
              onChange={e => e.target.files?.[0] && handleFileChange(e.target.files[0])}
            />
            <label htmlFor="file-upload" className="cursor-pointer flex flex-col items-center gap-2">
              <div className="w-10 h-10 rounded-lg bg-teal-50 text-teal-700 border border-teal-200/80 flex items-center justify-center">
                <UploadCloud size={20} />
              </div>
              <span className="text-xs sm:text-sm font-semibold text-slate-900">
                {selectedFile
                  ? (lang === 'ar' ? `تم اختيار: ${selectedFile.name}` : `Selected: ${selectedFile.name}`)
                  : t(lang, 'image_dropzone')}
              </span>
              <span className="text-[11px] text-slate-500">
                {t(lang, 'image_supported_types')} · {lang === 'ar' ? 'معالجة بالذاكرة بدون حفظ على القرص' : 'In-memory only'}
              </span>
            </label>

            {selectedFile && (
              <div className="mt-4 flex justify-center gap-2">
                <button type="button" onClick={resetAll} className="btn-ghost btn-sm">
                  {lang === 'ar' ? 'إلغاء' : 'Clear'}
                </button>
                <button
                  type="button"
                  onClick={handleRunAnalysis}
                  disabled={loading}
                  className="btn-primary btn-sm"
                >
                  {loading ? <RefreshCw size={13} className="spin" /> : <Activity size={13} />}
                  <span>{loading ? t(lang, 'image_analyzing_btn') : (lang === 'ar' ? 'تحليل الفحص الآن' : 'Run Analysis')}</span>
                </button>
              </div>
            )}

            {error && <div className="error-box mt-3 text-start">{error}</div>}
          </div>

          {/* Sample Quick-Triggers (Only 3 Working Clinical Pipelines) */}
          <div className="bg-white border border-slate-200/90 rounded-xl p-4 space-y-2.5">
            <span className="text-xs font-bold text-slate-700 block">
              {t(lang, 'sample_images_title')}
            </span>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => handleRunSample('prescription')}
                disabled={loading || !!loadingSample}
                className={`px-3 py-2 rounded-lg border text-xs font-semibold flex items-center justify-center gap-2 transition cursor-pointer ${
                  loadingSample === 'prescription' ? 'bg-teal-50 border-teal-500 text-teal-900' : 'bg-slate-50 hover:bg-white hover:border-teal-600 border-slate-200 text-slate-800'
                }`}
              >
                <Pill size={14} className="text-teal-700 shrink-0" />
                <span>{loadingSample === 'prescription' ? '...' : (lang === 'ar' ? 'روشتة' : 'Prescription')}</span>
              </button>

              <button
                type="button"
                onClick={() => handleRunSample('lab_report')}
                disabled={loading || !!loadingSample}
                className={`px-3 py-2 rounded-lg border text-xs font-semibold flex items-center justify-center gap-2 transition cursor-pointer ${
                  loadingSample === 'lab_report' ? 'bg-teal-50 border-teal-500 text-teal-900' : 'bg-slate-50 hover:bg-white hover:border-teal-600 border-slate-200 text-slate-800'
                }`}
              >
                <FileSpreadsheet size={14} className="text-teal-700 shrink-0" />
                <span>{loadingSample === 'lab_report' ? '...' : (lang === 'ar' ? 'تحاليل' : 'Lab Report')}</span>
              </button>

              <button
                type="button"
                onClick={() => handleRunSample('medical_scan')}
                disabled={loading || !!loadingSample}
                className={`px-3 py-2 rounded-lg border text-xs font-semibold flex items-center justify-center gap-2 transition cursor-pointer ${
                  loadingSample === 'medical_scan' ? 'bg-teal-50 border-teal-500 text-teal-900' : 'bg-slate-50 hover:bg-white hover:border-teal-600 border-slate-200 text-slate-800'
                }`}
              >
                <Layers size={14} className="text-teal-700 shrink-0" />
                <span>{loadingSample === 'medical_scan' ? '...' : (lang === 'ar' ? 'أشعة صدر' : 'Chest X-Ray')}</span>
              </button>
            </div>
          </div>
        </section>

        {/* RIGHT PANE (7 cols): Structured Clinical Findings */}
        <section className="lg:col-span-7 space-y-4">
          {!analysisResult ? (
            <div className="bg-white border border-slate-200/90 rounded-xl p-6 sm:p-8 space-y-4">
              <div className="flex items-center gap-2 text-xs font-mono font-semibold text-teal-700">
                <Activity size={14} />
                <span>{lang === 'ar' ? 'بانتظار المستند الطبي أو اختيار عينة' : 'AWAITING CLINICAL DOCUMENT OR SAMPLE'}</span>
              </div>
              <h2 className="text-lg font-bold text-slate-900">
                {lang === 'ar' ? 'مسارات الفحص السريري المدعومة' : 'Supported Clinical Verification Pipelines'}
              </h2>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2">
                <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/80 space-y-1">
                  <div className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
                    <Pill size={14} className="text-teal-700" />
                    <span>{lang === 'ar' ? 'الروشتات العلاجية' : 'Prescriptions'}</span>
                  </div>
                  <p className="text-[11.5px] text-slate-600 leading-relaxed">
                    {lang === 'ar'
                      ? 'استخراج الأسماء والجرعات ومطابقة المادة الفعالة مع أكثر من 28 ألف مستحضر مصري.'
                      : 'Handwritten & printed OCR matched against 28k+ real Egyptian commercial brands.'}
                  </p>
                </div>
                <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/80 space-y-1">
                  <div className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
                    <FileSpreadsheet size={14} className="text-teal-700" />
                    <span>{lang === 'ar' ? 'التحاليل المخبرية' : 'Laboratory Reports'}</span>
                  </div>
                  <p className="text-[11.5px] text-slate-600 leading-relaxed">
                    {lang === 'ar'
                      ? 'مقارنة القيم الرقمية بالنطاقات المرجعية القياسية مع إمكانية تعديل القيمة يدوياً.'
                      : 'Numeric extraction mapped to adult reference intervals with inline row editing.'}
                  </p>
                </div>
                <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/80 space-y-1">
                  <div className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
                    <Layers size={14} className="text-teal-700" />
                    <span>{lang === 'ar' ? 'أشعة الصدر (مرحلتان)' : '2-Stage Radiology'}</span>
                  </div>
                  <p className="text-[11.5px] text-slate-600 leading-relaxed">
                    {lang === 'ar'
                      ? 'موجه أمان للتمييز بين أشعة الصدر وغيرها مع خريطة Grad-CAM استرشادية.'
                      : 'Stage 1 modality safety router + Stage 2 DenseNet121 CXR + Grad-CAM.'}
                  </p>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              {/* 1. Top Clinical Status Card (Stage 1 Router / OCR Engine Pill) */}
              {statusInfo && (
                <div className={`bg-white border rounded-xl p-5 space-y-2.5 ${statusInfo.borderClass}`}>
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-[11px] font-semibold text-slate-500">
                          {getDocumentTitle()}
                        </span>

                        {/* OCR Engine Pill for Prescriptions & Lab Reports */}
                        {(analysisResult.modality === 'Prescription' || analysisResult.modality === 'Lab_Report') && analysisResult.stage2_result?.ocr_engine && (
                          <span className={`px-2 py-0.5 rounded font-mono text-[10.5px] font-semibold border ${
                            analysisResult.stage2_result.ocr_engine === 'gemini_vision'
                              ? 'bg-teal-50 text-teal-800 border-teal-200'
                              : 'bg-slate-100 text-slate-700 border-slate-200'
                          }`}>
                            {analysisResult.stage2_result.ocr_engine === 'gemini_vision'
                              ? (lang === 'ar' ? 'محرك القراءة: Gemini Vision' : 'OCR: Gemini Vision')
                              : (lang === 'ar' ? 'القراءة المحلية: Offline OCR' : 'OCR: Offline RapidOCR')}
                          </span>
                        )}

                        {/* Stage 1 Router Pill for Radiology */}
                        {analysisResult.stage2_result?.stage1_router && (
                          <span className="px-2 py-0.5 rounded font-mono text-[10.5px] font-semibold bg-slate-100 text-slate-700 border border-slate-200">
                            {(() => {
                              const dec = analysisResult.stage2_result.stage1_router.decision;
                              if (lang === 'ar') {
                                return dec === 'chest_xray'
                                  ? 'المرحلة 1: أشعة صدر'
                                  : dec === 'brain_mri'
                                  ? 'المرحلة 1: رنين مخ'
                                  : dec === 'bone_xray'
                                  ? 'المرحلة 1: أشعة عظام'
                                  : 'المرحلة 1: مرفوضة آلياً';
                              }
                              return dec === 'chest_xray'
                                ? 'Stage 1: Chest X-Ray'
                                : dec === 'brain_mri'
                                ? 'Stage 1: Brain MRI'
                                : dec === 'bone_xray'
                                ? 'Stage 1: Bone X-Ray'
                                : 'Stage 1: Blocked (Unsupported)';
                            })()}
                          </span>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        {statusInfo.icon}
                        <h2 className="text-base sm:text-lg font-bold text-slate-900">{statusInfo.title}</h2>
                      </div>
                    </div>

                    <span className={`px-2.5 py-1 rounded text-xs font-semibold border shrink-0 ${statusInfo.badgeBg}`}>
                      {statusInfo.category === 'all_normal' && (lang === 'ar' ? 'طبيعي' : 'Normal')}
                      {statusInfo.category === 'prescription_read' && (lang === 'ar' ? 'تم الاستخراج' : 'Extracted')}
                      {statusInfo.category === 'chest_xray_screened' && (lang === 'ar' ? 'فحص استرشادي' : 'CXR Screened')}
                      {statusInfo.category === 'needs_followup' && (lang === 'ar' ? 'مراجعة مختص' : 'Review Required')}
                      {statusInfo.category === 'abnormal' && (lang === 'ar' ? 'خارج النطاق' : 'Flagged')}
                    </span>
                  </div>

                  <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">{statusInfo.description}</p>
                </div>
              )}

              {/* 2A. LAB REPORT: Crisp Reference Table + Inline Value Editing */}
              {analysisResult.modality === 'Lab_Report' && (
                <div className="bg-white border border-slate-200/90 rounded-xl overflow-hidden">
                  <div className="px-4 py-3 bg-slate-50/70 border-b border-slate-200/80 flex items-center justify-between">
                    <h3 className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                      <FileSpreadsheet size={14} className="text-teal-700" />
                      <span>{t(lang, 'image_details_title')}</span>
                    </h3>
                    <span className="font-mono text-[11px] text-slate-500">
                      {lang === 'ar' ? 'اضغط على أيقونة التعديل لتصحيح القيمة' : 'Click edit icon for inline correction'}
                    </span>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-xs" dir={isRtl ? 'rtl' : 'ltr'}>
                      <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                        <tr>
                          <th className="p-3 text-start">{t(lang, 'test_name_col')}</th>
                          <th className="p-3 text-start">{t(lang, 'measured_val_col')}</th>
                          <th className="p-3 text-start">{t(lang, 'reference_col')}</th>
                          <th className="p-3 text-center">{t(lang, 'status_col')}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {getAnalytes().map((item: any, idx: number) => {
                          const status = (item.status || '').toUpperCase();
                          const isLow = status === 'LOW' || status.includes('منخفض');
                          const isHigh = status === 'HIGH' || status.includes('مرتفع');
                          const isNormal = !isLow && !isHigh;
                          const isEditing = editingRowIdx === idx;

                          return (
                            <tr key={idx} className="hover:bg-slate-50/60 transition">
                              <td className="p-3 font-semibold text-slate-900">
                                {lang === 'ar' ? (item.name_ar || item.name || item.test_name) : (item.name || item.test_name)}
                              </td>
                              <td className="p-3">
                                {isEditing ? (
                                  <div className="inline-flex items-center gap-1" dir="ltr">
                                    <input
                                      type="number"
                                      step="any"
                                      value={editDraftValue}
                                      onChange={e => setEditDraftValue(e.target.value)}
                                      className="w-20 px-2 py-1 border border-teal-600 rounded font-mono text-xs bg-white focus:outline-none"
                                      autoFocus
                                    />
                                    <button
                                      type="button"
                                      onClick={() => handleSaveLabEdit(idx, item)}
                                      className="p-1 text-emerald-700 hover:bg-emerald-50 rounded cursor-pointer"
                                      title={lang === 'ar' ? 'حفظ' : 'Save'}
                                    >
                                      <Check size={13} />
                                    </button>
                                    <button
                                      type="button"
                                      onClick={() => setEditingRowIdx(null)}
                                      className="p-1 text-slate-500 hover:bg-slate-100 rounded cursor-pointer"
                                      title={lang === 'ar' ? 'إلغاء' : 'Cancel'}
                                    >
                                      <X size={13} />
                                    </button>
                                  </div>
                                ) : (
                                  <div className="inline-flex items-center gap-1.5 font-mono tabular-nums font-semibold text-slate-900">
                                    <span>{item.value}</span>
                                    <span className="text-[11px] font-normal text-slate-500">{item.unit}</span>
                                    <button
                                      type="button"
                                      onClick={() => {
                                        setEditingRowIdx(idx);
                                        setEditDraftValue(String(item.value ?? ''));
                                      }}
                                      className="p-1 text-slate-400 hover:text-teal-700 hover:bg-slate-100 rounded transition cursor-pointer"
                                      title={lang === 'ar' ? 'تعديل القيمة' : 'Edit value'}
                                    >
                                      <Edit3 size={11} />
                                    </button>
                                  </div>
                                )}
                              </td>
                              <td className="p-3 font-mono tabular-nums text-slate-500 text-[11.5px]" dir="ltr">
                                {item.reference_range}
                              </td>
                              <td className="p-3 text-center">
                                {isLow && (
                                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded font-semibold text-[11px] bg-amber-50 text-amber-800 border border-amber-200">
                                    ↓ {t(lang, 'status_low')}
                                  </span>
                                )}
                                {isHigh && (
                                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded font-semibold text-[11px] bg-red-50 text-red-700 border border-red-200">
                                    ↑ {t(lang, 'status_high')}
                                  </span>
                                )}
                                {isNormal && (
                                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded font-semibold text-[11px] bg-emerald-50 text-emerald-700 border border-emerald-200">
                                    ✓ {t(lang, 'status_normal')}
                                  </span>
                                )}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* 2B. PRESCRIPTION: Structured Medication Rows + Active Ingredient + Collapsible Raw OCR */}
              {analysisResult.modality === 'Prescription' && (
                <div className="space-y-3">
                  <div className="bg-white border border-slate-200/90 rounded-xl overflow-hidden">
                    <div className="px-4 py-3 bg-slate-50/70 border-b border-slate-200/80 flex items-center justify-between">
                      <h3 className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                        <Pill size={14} className="text-teal-700" />
                        <span>{lang === 'ar' ? 'الأدوية المستخرجة والمطابقة' : 'Extracted & Matched Medications'}</span>
                      </h3>
                      <span className="font-mono tabular-nums text-[11px] font-semibold text-slate-500">
                        {getMedications().length} {lang === 'ar' ? 'مستحضرات' : 'items'}
                      </span>
                    </div>

                    {getMedications().length > 0 ? (
                      <div className="divide-y divide-slate-100">
                        {getMedications().map((m: any, idx: number) => {
                          const conf = typeof m.match_confidence === 'number' ? m.match_confidence : 0.9;
                          const isHighMatch = conf >= 0.88;
                          const dosageText = translateDosageInstruction(m.dosage, lang);
                          const dosageFormLabel = translateDosageForm(m.dosage_form, lang);

                          return (
                            <div key={idx} className="p-4 hover:bg-slate-50/50 transition space-y-2">
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <div className="flex items-center gap-2 min-w-0">
                                  <span className="font-mono text-[11px] text-slate-400">0{idx + 1}</span>
                                  <h4 className="font-bold text-sm text-slate-900 truncate" dir="ltr">
                                    {m.drug || m.drug_name || m.name}
                                  </h4>
                                </div>

                                <div className="flex items-center gap-1.5 shrink-0">
                                  <span className={`px-2 py-0.5 rounded font-mono tabular-nums text-[11px] font-semibold border ${
                                    isHighMatch
                                      ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                                      : 'bg-amber-50 text-amber-800 border-amber-200'
                                  }`}>
                                    {Math.round(conf * 100)}%
                                  </span>
                                </div>
                              </div>

                              <div className="flex flex-wrap items-center gap-1.5">
                                {m.active_ingredient && (
                                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-teal-50 text-teal-900 border border-teal-200/80">
                                    <span>{lang === 'ar' ? 'المادة الفعالة:' : 'Active:'}</span>
                                    <span className="font-mono" dir="ltr">{m.active_ingredient}</span>
                                  </span>
                                )}
                                {m.dosage_form && m.dosage_form !== 'Pharmaceutical Preparation' && m.dosage_form !== 'Pharmacy Product' && (
                                  <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-slate-100 text-slate-700 border border-slate-200">
                                    {dosageFormLabel}
                                  </span>
                                )}
                              </div>

                              <div className="text-xs text-slate-700 bg-slate-50 px-3 py-1.5 rounded-md border border-slate-200/70">
                                <span className="font-semibold text-slate-500 me-1.5">
                                  {lang === 'ar' ? 'الجرعة وطريقة الاستخدام:' : 'Dosage & Usage:'}
                                </span>
                                <span className="font-medium text-slate-900">{dosageText}</span>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="p-6 text-center space-y-1">
                        <p className="text-sm font-semibold text-slate-800">
                          {lang === 'ar' ? 'لم يتم تأكيد أسماء أدوية تلقائياً' : 'No High-Confidence Medication Match'}
                        </p>
                        <p className="text-xs text-slate-500">
                          {lang === 'ar'
                            ? 'راجع النص المقروء أدناه مع الصيدلي المعتمد لصرف العلاج بدقة.'
                            : 'Inspect the extracted OCR text below with a licensed pharmacist.'}
                        </p>
                      </div>
                    )}
                  </div>

                  {getOcrLines().length > 0 && (
                    <details className="group bg-white rounded-xl border border-slate-200/90 overflow-hidden">
                      <summary className="px-4 py-3 flex items-center justify-between cursor-pointer select-none hover:bg-slate-50 text-xs font-semibold text-slate-700 list-none">
                        <span className="flex items-center gap-2">
                          <FileText size={14} className="text-teal-700" />
                          <span>{lang === 'ar' ? 'النص المقروء من الصورة (Raw OCR)' : 'Raw Extracted Text'}</span>
                        </span>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-[11px] text-slate-400">
                            {getOcrLines().length} {lang === 'ar' ? 'سطر' : 'lines'}
                          </span>
                          <ChevronDown size={14} className="text-slate-400 transition-transform group-open:rotate-180" />
                        </div>
                      </summary>
                      <div className="p-3 border-t border-slate-100 bg-slate-50" dir="ltr">
                        <pre className="font-mono text-[11.5px] text-slate-700 whitespace-pre-wrap leading-relaxed">
                          {getOcrLines().join('\n')}
                        </pre>
                      </div>
                    </details>
                  )}
                </div>
              )}

              {/* 2C. RADIOLOGY: Stage 2 Indicators + Permanent Radiologist Banner OR Blocked Stage 1 Notice */}
              {isScreenedChestXRay ? (
                <div className="bg-white border border-slate-200/90 rounded-xl p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                    <div className="space-y-0.5">
                      <span className="font-mono text-[11px] text-slate-400 block">
                        {lang === 'ar' ? 'المرحلة 2' : 'STAGE 2'} · {analysisResult.stage2_result.specialist_model || 'torchxrayvision DenseNet121'}
                      </span>
                      <h3 className="text-sm font-bold text-slate-900">
                        {lang === 'ar' ? 'المؤشرات الإشعاعية الاسترشادية للصدر' : 'Thoracic Radiograph Screening Indicators'}
                      </h3>
                    </div>
                    <span className="font-mono tabular-nums text-[11px] font-semibold px-2.5 py-1 rounded bg-teal-50 text-teal-800 border border-teal-200">
                      {lang === 'ar' ? analysisResult.stage2_result.overall_tier_ar : analysisResult.stage2_result.overall_tier}
                    </span>
                  </div>

                  <div className="space-y-2">
                    {(analysisResult.stage2_result?.top_indicators || []).map((ind: any, idx: number) => {
                      const isPos = Boolean(ind.positive_indicator);
                      const tierEn = ind.confidence_level || 'Low';
                      const tierAr = ind.confidence_level_ar || 'منخفض';
                      return (
                        <div key={idx} className={`p-3 rounded-lg border flex items-center justify-between gap-2 ${isPos ? 'bg-amber-50/40 border-amber-300' : 'bg-slate-50/60 border-slate-200'}`}>
                          <div className="min-w-0">
                            <div className="text-xs sm:text-sm font-semibold text-slate-900">
                              {lang === 'ar' ? ind.label_ar : ind.label_en}
                            </div>
                            <div className="font-mono text-[11px] text-slate-500" dir="ltr">
                              {ind.pathology}
                            </div>
                          </div>
                          <span className={`shrink-0 px-2.5 py-0.5 rounded font-mono text-[11px] font-semibold border ${
                            tierEn === 'High'
                              ? 'bg-red-50 text-red-700 border-red-200'
                              : tierEn === 'Moderate'
                              ? 'bg-amber-50 text-amber-800 border-amber-200'
                              : 'bg-white text-slate-600 border-slate-200'
                          }`}>
                            {lang === 'ar' ? `${tierAr} (${tierEn})` : `${tierEn} Tier`}
                          </span>
                        </div>
                      );
                    })}
                  </div>

                  {/* Permanent Radiologist Verification Banner */}
                  <div className="p-3.5 rounded-lg bg-amber-50/80 border border-amber-300 flex items-start gap-2.5 text-xs text-amber-950 leading-relaxed">
                    <ShieldAlert size={16} className="text-amber-700 shrink-0 mt-0.5" />
                    <span>
                      {lang === 'ar'
                        ? (analysisResult.stage2_result?.disclaimer_ar || 'تنبيه طبي إلزامي: نتائج تحليل الأشعة بالذكاء الاصطناعي استرشادية فقط وليست تشخيصاً نهائياً؛ يجب مراجعة استشاري الأشعة.')
                        : (analysisResult.stage2_result?.disclaimer_en || 'Mandatory Clinical Notice: Automated Chest X-Ray indicators are screening aids only. Formal radiologist review is required.')}
                    </span>
                  </div>
                </div>
              ) : (analysisResult.modality === 'Medical_Scan' || analysisResult.stage2_result?.status === 'not_available') && (
                <div className="bg-amber-50/50 border border-amber-300 rounded-xl p-5 space-y-2.5">
                  <div className="flex items-center gap-2 text-sm font-bold text-amber-950">
                    <ShieldAlert size={17} className="text-amber-700 shrink-0" />
                    <span>{lang === 'ar' ? 'الفحص الآلي غير متاح لهذه الصورة' : 'Automated Scan Analysis Not Available'}</span>
                  </div>
                  <p className="text-xs sm:text-sm text-amber-900 leading-relaxed">
                    {lang === 'ar'
                      ? (analysisResult.stage2_result?.message || 'تم إيقاف الفحص الآلي في المرحلة الأولى لأن هذا النوع يتطلب فحصاً مباشراً من الطبيب المختص أو استشاري الأشعة.')
                      : (analysisResult.stage2_result?.message_en || 'Blocked safely at Stage 1 router; direct evaluation by a qualified specialist or radiologist is required.')}
                  </p>
                </div>
              )}

              {/* Raw OCR Accordion for Lab Reports */}
              {analysisResult.extracted_text && analysisResult.modality === 'Lab_Report' && (
                <div>
                  <button
                    type="button"
                    onClick={() => setShowRawText(!showRawText)}
                    className="text-xs text-slate-500 hover:text-teal-800 inline-flex items-center gap-1 font-semibold cursor-pointer"
                  >
                    <span>{showRawText ? t(lang, 'image_hide_raw_text') : t(lang, 'image_show_raw_text')}</span>
                    {showRawText ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                  </button>
                  {showRawText && (
                    <pre className="mt-2 p-3 bg-slate-900 text-slate-200 rounded-lg text-xs font-mono whitespace-pre-wrap leading-relaxed max-h-44 overflow-y-auto" dir="ltr">
                      {analysisResult.extracted_text}
                    </pre>
                  )}
                </div>
              )}

              {/* 3. Next Clinical Step & Specialty Consultation CTA */}
              <div className="bg-white border border-slate-200/90 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-0.5">
                  <span className="text-[11px] font-mono text-slate-400 block">
                    {lang === 'ar' ? 'الخطوة الطبية التالية' : 'NEXT CLINICAL STEP'}
                  </span>
                  <div className="text-xs sm:text-sm font-semibold text-slate-900">
                    {lang === 'ar'
                      ? `مراجعة النتائج مع ${specialtyInfo.titleAr}`
                      : `Review findings with a ${specialtyInfo.titleEn}`}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => navigate(`/providers?specialty=${encodeURIComponent(specialtyInfo.specialty)}`)}
                  className="btn-primary btn-sm shrink-0"
                >
                  <Stethoscope size={14} />
                  <span>{lang === 'ar' ? 'استعراض العيادات والمستشفيات' : 'Find Specialists'}</span>
                  {isRtl ? <ArrowLeft size={14} /> : <ArrowRight size={14} />}
                </button>
              </div>
            </div>
          )}
        </section>
      </div>

      {/* ── Collapsible Past Analyses Log ─────────────────────── */}
      {pastAnalyses.length > 0 && (
        <div className="pt-4 border-t border-slate-200/90">
          <button
            type="button"
            onClick={() => setShowHistory(!showHistory)}
            className="w-full flex items-center justify-between px-4 py-3 bg-white rounded-xl border border-slate-200/90 hover:border-teal-600/60 transition text-slate-800 font-semibold text-xs sm:text-sm cursor-pointer"
          >
            <span className="flex items-center gap-2">
              <Clock size={15} className="text-teal-700" />
              <span>{lang === 'ar' ? 'سجل الفحوصات والتحاليل السابقة' : 'Previous Document Analyses'}</span>
              <span className="font-mono text-[11px] text-slate-400">({pastAnalyses.length})</span>
            </span>
            {showHistory ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
          </button>

          {showHistory && (
            <div className="mt-2.5 space-y-2">
              {pastAnalyses.slice(0, 6).map(record => {
                const dateStr = new Date(record.created_at).toLocaleDateString(lang === 'ar' ? 'ar-EG' : 'en-US', {
                  day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
                });
                const mod = record.modality?.toLowerCase() || '';
                const typeLabel =
                  mod === 'prescription' ? (lang === 'ar' ? 'روشتة علاجية' : 'Prescription')
                  : mod === 'lab_report' ? (lang === 'ar' ? 'تقرير تحاليل' : 'Lab Report')
                  : (lang === 'ar' ? 'أشعة تشخيصية' : 'Medical Scan');

                return (
                  <div
                    key={record.id}
                    className="px-4 py-2.5 bg-white rounded-lg border border-slate-200/90 flex flex-wrap items-center justify-between gap-2"
                  >
                    <div className="flex items-center gap-2.5">
                      <FileText size={14} className="text-teal-700 shrink-0" />
                      <div>
                        <span className="font-semibold text-xs text-slate-900">{typeLabel}</span>
                        <span className="font-mono text-[11px] text-slate-400 ms-2" dir="ltr">{record.original_filename}</span>
                        <span className="font-mono tabular-nums text-[11px] text-slate-400 ms-2">{dateStr}</span>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => {
                        clearInlineEdits();
                        setAnalysisResult({
                          id: record.id,
                          original_filename: record.original_filename,
                          modality: record.modality || 'Medical_Scan',
                          stage1_confidence: record.stage1_confidence || 0.9,
                          stage1_features: record.features || {},
                          stage2_result: record.stage2_result || {},
                          extracted_text: record.extracted_text,
                          created_at: record.created_at,
                        });
                        setRadiologyView(record.stage2_result?.gradcam_overlay_base64 ? 'gradcam' : 'original');
                        window.scrollTo({ top: 0, behavior: 'smooth' });
                      }}
                      className="text-xs font-semibold text-teal-800 hover:bg-teal-50 px-2.5 py-1 rounded border border-teal-200 transition cursor-pointer"
                    >
                      {lang === 'ar' ? 'فتح في العارض' : 'Inspect'}
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
