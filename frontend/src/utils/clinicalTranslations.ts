// Shared clinical bilingual normalization & display translators for dynamic API payloads.

const SPECIALTY_MAP: Record<string, { ar: string; en: string }> = {
  'cardiology': { ar: 'أمراض القلب والأوعية الدموية', en: 'Cardiology' },
  'internal medicine': { ar: 'أمراض باطنة عامة', en: 'Internal Medicine' },
  'gastroenterology': { ar: 'باطنة وجهاز هضمي', en: 'Gastroenterology' },
  'pulmonology': { ar: 'أمراض صدرية وتنفسية', en: 'Pulmonology' },
  'pulmonology & ent': { ar: 'أمراض صدرية وجهاز تنفسي / أنف وأذن وحنجرة', en: 'Pulmonology & ENT' },
  'ent': { ar: 'أنف وأذن وحنجرة', en: 'ENT' },
  'ent (otolaryngology)': { ar: 'أنف وأذن وحنجرة', en: 'ENT (Otolaryngology)' },
  'dermatology': { ar: 'أمراض جلدية وتناسلية', en: 'Dermatology' },
  'neurology': { ar: 'أمراض المخ والأعصاب', en: 'Neurology' },
  'orthopedics': { ar: 'جراحة العظام والروماتيزم', en: 'Orthopedics' },
  'ophthalmology': { ar: 'طب وجراحة العيون', en: 'Ophthalmology' },
  'endocrinology': { ar: 'غدد صماء وسكر', en: 'Endocrinology' },
  'endocrinology & diabetes': { ar: 'غدد صماء وسكر', en: 'Endocrinology & Diabetes' },
  'pediatrics': { ar: 'طب الأطفال وحديثي الولادة', en: 'Pediatrics' },
  'obstetrics & gynecology': { ar: 'أمراض النساء والتوليد', en: 'Obstetrics & Gynecology' },
  'obstetrics & gynecology (ob/gyn)': { ar: 'أمراض النساء والتوليد', en: 'Obstetrics & Gynecology (OB/GYN)' },
  'obstetrics and gynecology': { ar: 'أمراض النساء والتوليد', en: 'Obstetrics and Gynecology' },
  'urology': { ar: 'المسالك البولية', en: 'Urology' },
  'nephrology': { ar: 'أمراض الكلى', en: 'Nephrology' },
  'rheumatology': { ar: 'الروماتيزم والمفاصل', en: 'Rheumatology' },
  'psychiatry': { ar: 'الطب النفسي وعلاج الإدمان', en: 'Psychiatry' },
  'oncology': { ar: 'طب الأورام', en: 'Oncology' },
  'surgery': { ar: 'الجراحة العامة', en: 'General Surgery' },
  'general surgery': { ar: 'الجراحة العامة', en: 'General Surgery' },
  'vascular surgery': { ar: 'جراحة الأوعية الدموية', en: 'Vascular Surgery' },
  'general practice': { ar: 'طب عام وطب أسرة', en: 'General Practice' },
  'emergency medicine': { ar: 'طب الطوارئ والحالات الحرجة', en: 'Emergency Medicine' },
};

const CITY_MAP: Record<string, { ar: string; en: string }> = {
  'tanta': { ar: 'طنطا', en: 'Tanta' },
  'cairo': { ar: 'القاهرة', en: 'Cairo' },
  'shebin el-kom': { ar: 'شبين الكوم', en: 'Shebin El-Kom' },
  'menouf': { ar: 'منوف', en: 'Menouf' },
  'banha': { ar: 'بنها', en: 'Banha' },
  'el-mahalla el-kubra': { ar: 'المحلة الكبرى', en: 'El-Mahalla El-Kubra' },
  'berket el-sabaa': { ar: 'بركة السبع', en: 'Berket El-Sabaa' },
  'alexandria': { ar: 'الإسكندرية', en: 'Alexandria' },
  'mansoura': { ar: 'المنصورة', en: 'Mansoura' },
  'zagazig': { ar: 'الزقازيق', en: 'Zagazig' },
  'assiut': { ar: 'أسيوط', en: 'Assiut' },
  'gharbia': { ar: 'الغربية', en: 'Gharbia' },
  'menoufia': { ar: 'المنوفية', en: 'Menoufia' },
  'qalyubia': { ar: 'القليوبية', en: 'Qalyubia' },
};

const DOSAGE_FORM_MAP: Record<string, { ar: string; en: string }> = {
  'tablets': { ar: 'أقراص', en: 'Tablets' },
  'tablets / capsules': { ar: 'أقراص / كبسولات', en: 'Tablets / Capsules' },
  'capsules': { ar: 'كبسولات', en: 'Capsules' },
  'nasal spray': { ar: 'بخاخ أنف', en: 'Nasal Spray' },
  'spray': { ar: 'بخاخ', en: 'Spray' },
  'syrup': { ar: 'شراب', en: 'Syrup' },
  'oral suspension': { ar: 'معلق فموي', en: 'Oral Suspension' },
  'oral liquid': { ar: 'سائل فموي', en: 'Oral Liquid' },
  'drops': { ar: 'قطرة / نقط', en: 'Drops' },
  'eye drops / ophthalmic': { ar: 'قطرة للعين', en: 'Eye Drops / Ophthalmic' },
  'ear drops': { ar: 'قطرة للأذن', en: 'Ear Drops' },
  'injection / ampoules': { ar: 'حقن / أمبولات', en: 'Injection / Ampoules' },
  'inhaler / nebules': { ar: 'بخاخ استنشاق / جلسات', en: 'Inhaler / Nebules' },
  'suppositories': { ar: 'لبوس شرجي / مهبلي', en: 'Suppositories' },
  'sachets / powder': { ar: 'أكياس فوار / بودرة', en: 'Sachets / Powder' },
  'topical cream / ointment': { ar: 'كريم / مرهم موضعي', en: 'Topical Cream / Ointment' },
};

const DOSAGE_PHRASE_PAIRS: Array<{ ar: string; en: string }> = [
  { ar: 'مرتين يومياً (كل 12 ساعة)', en: 'Twice daily (every 12 hours)' },
  { ar: 'بخة مرتين يومياً (كل 12 ساعة)', en: '1 spray twice daily (every 12 hours)' },
  { ar: '3 مرات يومياً (كل 8 ساعات)', en: '3 times daily (every 8 hours)' },
  { ar: 'مرة واحدة يومياً (كل 24 ساعة)', en: 'Once daily (every 24 hours)' },
  { ar: 'قرص كل 12 ساعة', en: '1 tablet every 12 hours' },
  { ar: 'قرص مساءً', en: '1 tablet in the evening' },
  { ar: 'حسب الوصفة', en: 'As prescribed' },
  { ar: 'حسب إرشادات الطبيب', en: 'As directed by physician' },
  { ar: 'قرص واحد يومياً صباحاً قبل الإفطار', en: '1 tablet once daily in the morning before breakfast' },
  { ar: 'قرص واحد عند النوم لمدة 3 أشهر', en: '1 tablet at bedtime for 3 months' },
  { ar: 'قرص واحد يومياً بعد الوجبة الرئيسية', en: '1 tablet daily after main lunch' },
  { ar: 'كبسولة واحدة قبل الإفطار بـ 30 دقيقة لمدة 14 يوماً', en: '1 capsule 30 min before breakfast for 14 days' },
  { ar: 'كبسولة واحدة ليلاً', en: '1 capsule nightly' },
];

export function translateSpecialty(raw: string | undefined, lang: 'ar' | 'en'): string {
  if (!raw) return '';
  const clean = raw.trim();
  const key = clean.toLowerCase();
  if (SPECIALTY_MAP[key]) {
    return SPECIALTY_MAP[key][lang];
  }
  for (const [, val] of Object.entries(SPECIALTY_MAP)) {
    if (val.ar === clean || val.en.toLowerCase() === key) {
      return val[lang];
    }
  }
  return clean;
}

export function translateCity(city: string | undefined, lang: 'ar' | 'en'): string {
  if (!city) return '';
  const key = city.trim().toLowerCase();
  return CITY_MAP[key] ? CITY_MAP[key][lang] : city;
}

export function translateDosageForm(form: string | undefined, lang: 'ar' | 'en'): string {
  if (!form) return '';
  const clean = form.trim();
  const key = clean.toLowerCase();
  return DOSAGE_FORM_MAP[key] ? DOSAGE_FORM_MAP[key][lang] : clean;
}

export function translateDosageInstruction(dosage: string | undefined, lang: 'ar' | 'en'): string {
  if (!dosage || dosage.trim() === 'حسب الوصفة' || dosage.trim() === 'حسب إرشادات الطبيب') {
    return lang === 'ar' ? 'حسب إرشادات الطبيب' : 'As directed by physician';
  }
  const clean = dosage.trim();
  const low = clean.toLowerCase();

  for (const pair of DOSAGE_PHRASE_PAIRS) {
    if (clean === pair.ar || low === pair.en.toLowerCase()) {
      return pair[lang];
    }
  }

  if (lang === 'en') {
    let out = clean
      .replace(/مرتين يومياً\s*\(كل 12 ساعة\)/g, 'Twice daily (every 12 hours)')
      .replace(/3 مرات يومياً\s*\(كل 8 ساعات\)/g, '3 times daily (every 8 hours)')
      .replace(/مرة واحدة يومياً\s*\(كل 24 ساعة\)/g, 'Once daily (every 24 hours)')
      .replace(/كل 12 ساعة/g, 'every 12 hours')
      .replace(/كل 8 ساعات/g, 'every 8 hours')
      .replace(/كل 24 ساعة/g, 'every 24 hours')
      .replace(/قبل الأكل/g, 'before meals')
      .replace(/بعد الأكل/g, 'after meals')
      .replace(/قرص/g, 'tablet')
      .replace(/كبسولة/g, 'capsule')
      .replace(/بخة/g, 'spray');
    return out;
  }

  let outAr = clean
    .replace(/every 12 hours/gi, 'كل 12 ساعة')
    .replace(/every 8 hours/gi, 'كل 8 ساعات')
    .replace(/every 24 hours/gi, 'كل 24 ساعة')
    .replace(/once daily/gi, 'مرة يومياً')
    .replace(/twice daily/gi, 'مرتين يومياً')
    .replace(/at bedtime/gi, 'عند النوم')
    .replace(/before breakfast/gi, 'قبل الإفطار')
    .replace(/when needed/gi, 'عند اللزوم')
    .replace(/\btablets?\b/gi, 'قرص')
    .replace(/\bcapsules?\b/gi, 'كبسولة');
  return outAr;
}

export function formatSymptomKeyEn(sym: string): string {
  const s = sym.replace(/_/g, ' ').trim();
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : sym;
}
