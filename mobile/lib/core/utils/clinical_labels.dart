import '../../models/assessment_model.dart';
import '../../models/image_analysis_model.dart';
import '../../models/radiology_model.dart';

/// Centralized bilingual (Arabic / English) clinical translation helpers
/// aligned with the React web application's `clinicalTranslations.ts`.
abstract final class ClinicalLabels {
  static const Map<String, String> _specialtyEnToAr = <String, String>{
    'cardiology': 'أمراض القلب والأوعية الدموية',
    'internal medicine': 'باطنة عامة',
    'pediatrics': 'طب الأطفال وحديثي الولادة',
    'dermatology': 'جلدية وتناسلية',
    'orthopedics': 'عظام ومفاصل',
    'neurology': 'مخ وأعصاب',
    'pulmonology': 'أمراض صدرية وجهاز تنفسي',
    'ent': 'أنف وأذن وحنجرة',
    'ent (otolaryngology)': 'أنف وأذن وحنجرة',
    'gastroenterology': 'جهاز هضمي وكبد',
    'obstetrics & gynecology (ob/gyn)': 'نساء وتوليد',
    'obstetrics and gynecology': 'نساء وتوليد',
    'emergency medicine': 'طب الطوارئ والحالات الحرجة',
    'ophthalmology': 'طب وجراحة العيون',
    'endocrinology': 'الغدد الصماء والسكري',
    'urology': 'المسالك البولية',
    'nephrology': 'أمراض الكلى',
    'psychiatry': 'الطب النفسي وعلاج الإدمان',
    'oncology': 'الأورام',
    'surgery': 'جراحة عامة',
    'vascular surgery': 'جراحة الأوعية الدموية',
    'neurology / radiology': 'مخ وأعصاب / أشعة تشخيصية',
    'orthopedics / radiology': 'عظام ومفاصل / أشعة تشخيصية',
    'pulmonology / radiology': 'أمراض صدرية / أشعة تشخيصية',
    'radiologist / primary care physician': 'استشاري أشعة / طبيب باطنة',
  };

  static const Map<String, String> _cityEnToAr = <String, String>{
    'tanta': 'طنطا',
    'shebin el-kom': 'شبين الكوم',
    'menouf': 'منوف',
    'banha': 'بنها',
    'el-mahalla el-kubra': 'المحلة الكبرى',
    'mahalla': 'المحلة الكبرى',
    'berket el-sabaa': 'بركة السبع',
    'cairo': 'القاهرة',
    'alexandria': 'الإسكندرية',
    'mansoura': 'المنصورة',
    'zagazig': 'الزقازيق',
    'assiut': 'أسيوط',
  };

  static const Map<String, String> _dosageFormAr = <String, String>{
    'tablets': 'أقراص',
    'tablet': 'أقراص',
    'capsules': 'كبسولات',
    'capsule': 'كبسولات',
    'nasal spray': 'بخاخ للأنف',
    'spray': 'بخاخ',
    'syrup': 'شراب',
    'suspension': 'معلق شراب',
    'ampoules': 'أمبولات حقن',
    'vial': 'فيال حقن',
    'cream': 'كريم موضعي',
    'ointment': 'مرهم',
    'gel': 'جل موضعي',
    'drops': 'نقط',
    'eye drops': 'قطرة للعين',
    'suppository': 'لبوس',
    'sachets': 'أكياس فوار',
    'inhaler': 'بخاخ للصدر',
  };

  static String translateSpecialty(String? specialty, {required bool isArabic}) {
    final raw = (specialty ?? '').trim();
    if (raw.isEmpty) {
      return isArabic ? 'باطنة عامة' : 'Internal Medicine';
    }
    if (!isArabic) {
      return raw;
    }
    final mapped = _specialtyEnToAr[raw.toLowerCase()];
    if (mapped != null) return mapped;
    return raw;
  }

  static String translateCity(String? city, {required bool isArabic}) {
    final raw = (city ?? '').trim();
    if (raw.isEmpty) return '';
    if (!isArabic) return raw;
    return _cityEnToAr[raw.toLowerCase()] ?? raw;
  }

  static String translateDosageForm(String? form, {required bool isArabic}) {
    final raw = (form ?? '').trim();
    if (raw.isEmpty) return '';
    if (!isArabic) return raw;
    return _dosageFormAr[raw.toLowerCase()] ?? raw;
  }

  static String formatDoctorDisplay({
    String? title,
    String? name,
    required bool isArabic,
  }) {
    final cleanNameInput = (name ?? '').trim();
    if (cleanNameInput.isEmpty) return '';
    final cleanTitle = (title ?? 'استشاري').trim();

    const deptKeywords = <String>[
      'مستشفى',
      'مركز',
      'قسم',
      'عيادات',
      'وحدة',
      'طوارئ',
    ];
    if (deptKeywords.any(cleanNameInput.contains)) {
      return cleanNameInput;
    }

    var cleanName = cleanNameInput
        .replaceAll(RegExp(r'\s*—\s*(استشاري|أخصائي|أ\.د\.?.*)$'), '')
        .replaceFirst(RegExp(r'^أ\.د\.?\s*(د\.?\s*)?'), '')
        .replaceFirst(RegExp(r'^استشاري\s*(د\.?\s*)?'), '')
        .replaceFirst(RegExp(r'^أخصائي\s*(د\.?\s*)?'), '')
        .replaceFirst(RegExp(r'^د\.?\s*'), '')
        .trim();

    if (!isArabic) {
      if (cleanTitle.contains('أ.د') ||
          cleanTitle.contains('أستاذ') ||
          cleanTitle.toLowerCase().contains('prof')) {
        return 'Prof. Dr. $cleanName';
      }
      if (cleanTitle.contains('استشاري') ||
          cleanTitle.toLowerCase().contains('consultant')) {
        return 'Dr. $cleanName — Consultant';
      }
      if (cleanTitle.contains('أخصائي') ||
          cleanTitle.toLowerCase().contains('specialist')) {
        return 'Dr. $cleanName — Specialist';
      }
      return 'Dr. $cleanName';
    }

    if (cleanTitle.contains('أ.د') || cleanTitle.contains('أستاذ')) {
      return 'أ.د. $cleanName';
    }
    if (cleanTitle.contains('استشاري')) {
      return 'د. $cleanName — استشاري';
    }
    if (cleanTitle.contains('أخصائي')) {
      return 'د. $cleanName — أخصائي';
    }
    return cleanTitle.isNotEmpty ? '$cleanTitle / د. $cleanName' : 'د. $cleanName';
  }

  static String formatTriageSummary({
    required AssessmentModel assessment,
    required bool isArabic,
  }) {
    final condition = isArabic
        ? (assessment.top1DiseaseAr ??
            assessment.top1NameAr ??
            assessment.top1Disease ??
            '-')
        : (assessment.top1DiseaseEn ?? assessment.top1Disease ?? '-');
    final specialty = isArabic
        ? (assessment.specialtyDisplayAr ??
            assessment.specialtyAr ??
            translateSpecialty(assessment.specialty, isArabic: true))
        : (assessment.specialtyDisplay ??
            translateSpecialty(assessment.specialty, isArabic: false));
    final urgency = isArabic
        ? (assessment.urgencyAr ??
            (assessment.isCriticalEmergency
                ? 'طوارئ عاجلة'
                : assessment.isUrgent
                    ? 'فحص عاجل خلال 24 ساعة'
                    : 'مراجعة عيادة'))
        : (assessment.urgency ??
            (assessment.isCriticalEmergency
                ? 'Emergency'
                : assessment.isUrgent
                    ? 'Urgent'
                    : 'Routine'));

    final localDt = assessment.createdAt.toLocal();
    final dateStr =
        '${localDt.year}-${localDt.month.toString().padLeft(2, '0')}-${localDt.day.toString().padLeft(2, '0')} '
        '${localDt.hour.toString().padLeft(2, '0')}:${localDt.minute.toString().padLeft(2, '0')}';

    final symptomsList = isArabic
        ? (assessment.confirmedSymptomsAr.isNotEmpty
            ? assessment.confirmedSymptomsAr
            : assessment.extractedSymptomsAr)
        : (assessment.confirmedSymptoms.isNotEmpty
            ? assessment.confirmedSymptoms
            : assessment.extractedSymptoms);
    final symptomsText = assessment.rawText.trim().isNotEmpty
        ? assessment.rawText.trim()
        : symptomsList.join(isArabic ? '، ' : ', ');

    final buf = StringBuffer()
      ..writeln(
        isArabic
            ? 'ملخص الحالة الطبية للطبيب — ابن النيل'
            : 'Clinical Summary for Doctor — Ebn El Nil',
      )
      ..writeln('${isArabic ? 'التاريخ' : 'Date'}: $dateStr')
      ..writeln(
        '${isArabic ? 'الأعراض المسجلة' : 'Reported Symptoms'}: ${symptomsText.isEmpty ? '-' : symptomsText}',
      )
      ..writeln('${isArabic ? 'الاحتمال المبدئي' : 'Condition'}: $condition')
      ..writeln(
        '${isArabic ? 'التخصص الموصى به' : 'Recommended Specialty'}: $specialty',
      )
      ..writeln('${isArabic ? 'مستوى الخطورة' : 'Urgency Level'}: $urgency');

    final tips = assessment.localizedHomeCareTips(isArabic: isArabic);
    if (tips.isNotEmpty) {
      buf.writeln(
        '${isArabic ? 'إرشادات مؤقتة' : 'Temporary Care'}: ${tips.take(3).join(' | ')}',
      );
    }
    buf.write(
      isArabic
          ? 'تنبيه: هذا الملخص للتوجيه الاسترشادي فقط ولا يغني عن الكشف الطبي.'
          : 'Disclaimer: Clinical decision support only; consult a licensed physician.',
    );
    return buf.toString();
  }

  static String formatRadiologySummary({
    required RadiologyResultModel result,
    required bool isArabic,
  }) {
    final specialty =
        translateSpecialty(result.recommendedSpecialty, isArabic: isArabic);
    final summary = isArabic ? result.summaryAr : result.summaryEn;
    final topFindings = result.findings
        .take(3)
        .map((f) =>
            '${isArabic ? f.labelAr : f.labelEn} (${(f.score * 100).toStringAsFixed(0)}%)')
        .join(', ');

    final buf = StringBuffer()
      ..writeln(
        isArabic
            ? 'ملخص فحص الأشعة — ابن النيل'
            : 'Radiology Screening Summary — Ebn El Nil',
      )
      ..writeln('${isArabic ? 'نوع الفحص' : 'Modality'}: ${result.modality}')
      ..writeln(
        '${isArabic ? 'التخصص الموصى به' : 'Recommended Specialty'}: $specialty',
      );
    if (topFindings.isNotEmpty) {
      buf.writeln('${isArabic ? 'المؤشرات' : 'Indicators'}: $topFindings');
    }
    if (summary.isNotEmpty) {
      buf.writeln('${isArabic ? 'الخلاصة' : 'Summary'}: $summary');
    }
    buf.write(isArabic ? result.disclaimerAr : result.disclaimer);
    return buf.toString();
  }

  static String formatDocumentSummary({
    required ImageUploadModel document,
    required bool isArabic,
  }) {
    final buf = StringBuffer()
      ..writeln(
        isArabic
            ? 'ملخص تحليل المستند — ابن النيل'
            : 'Document Analysis Summary — Ebn El Nil',
      )
      ..writeln('${isArabic ? 'النوع' : 'Modality'}: ${document.modality}');
    if (document.medications.isNotEmpty) {
      final meds = document.medications.take(4).map((m) => m.name).join(', ');
      buf.writeln('${isArabic ? 'الأدوية' : 'Medications'}: $meds');
    }
    if (document.analytes.isNotEmpty) {
      final labs = document.analytes
          .take(5)
          .map((a) => '${isArabic ? (a.nameAr ?? a.name) : a.name}: ${a.value} ${a.unit} (${a.status})')
          .join(', ');
      buf.writeln('${isArabic ? 'التحاليل' : 'Analytes'}: $labs');
    }
    if ((document.suggestedSpecialty ?? '').isNotEmpty) {
      final spec = translateSpecialty(document.suggestedSpecialty, isArabic: isArabic);
      buf.writeln('${isArabic ? 'التخصص' : 'Specialty'}: $spec');
    }
    buf.write(
      isArabic
          ? 'تنبيه: يرجى مراجعة الطبيب أو الصيدلي المختص قبل التنفيذ.'
          : 'Disclaimer: Review with a qualified physician or pharmacist.',
    );
    return buf.toString();
  }
}

class QuickCityPreset {
  const QuickCityPreset({
    required this.key,
    required this.labelAr,
    required this.labelEn,
    required this.lat,
    required this.lng,
  });

  final String key;
  final String labelAr;
  final String labelEn;
  final double lat;
  final double lng;

  static const List<QuickCityPreset> presets = <QuickCityPreset>[
    QuickCityPreset(
      key: 'Tanta',
      labelAr: 'طنطا',
      labelEn: 'Tanta',
      lat: 30.7965,
      lng: 31.0004,
    ),
    QuickCityPreset(
      key: 'Shebin El-Kom',
      labelAr: 'شبين الكوم',
      labelEn: 'Shebin El-Kom',
      lat: 30.5586,
      lng: 31.0119,
    ),
    QuickCityPreset(
      key: 'Menouf',
      labelAr: 'منوف',
      labelEn: 'Menouf',
      lat: 30.4658,
      lng: 30.9315,
    ),
    QuickCityPreset(
      key: 'Banha',
      labelAr: 'بنها',
      labelEn: 'Banha',
      lat: 30.4648,
      lng: 31.1832,
    ),
    QuickCityPreset(
      key: 'El-Mahalla El-Kubra',
      labelAr: 'المحلة الكبرى',
      labelEn: 'Mahalla',
      lat: 30.9685,
      lng: 31.1636,
    ),
    QuickCityPreset(
      key: 'Berket El-Sabaa',
      labelAr: 'بركة السبع',
      labelEn: 'Berket El-Sabaa',
      lat: 30.6318,
      lng: 31.0782,
    ),
    QuickCityPreset(
      key: 'Cairo',
      labelAr: 'القاهرة',
      labelEn: 'Cairo',
      lat: 30.0444,
      lng: 31.2357,
    ),
    QuickCityPreset(
      key: 'Alexandria',
      labelAr: 'الإسكندرية',
      labelEn: 'Alexandria',
      lat: 31.2001,
      lng: 29.9187,
    ),
    QuickCityPreset(
      key: 'Mansoura',
      labelAr: 'المنصورة',
      labelEn: 'Mansoura',
      lat: 31.0409,
      lng: 31.3785,
    ),
  ];
}
