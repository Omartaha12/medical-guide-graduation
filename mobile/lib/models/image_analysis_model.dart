import 'package:flutter/foundation.dart' show immutable;

import 'radiology_model.dart';

@immutable
class MedicationItemModel {
  const MedicationItemModel({
    required this.name,
    this.dosage = '',
    this.dosageForm,
    this.activeIngredient,
    this.matchedPharmacyProduct,
    this.matchConfidence = 0.9,
    this.source,
  });

  final String name;
  final String dosage;
  final String? dosageForm;
  final String? activeIngredient;
  final String? matchedPharmacyProduct;
  final double matchConfidence;
  final String? source;

  factory MedicationItemModel.fromJson(Map<String, dynamic> json) {
    final resolvedName =
        (json['drug'] ?? json['drug_name'] ?? json['name'] ?? '').toString();
    return MedicationItemModel(
      name: resolvedName,
      dosage: (json['dosage'] ?? '').toString(),
      dosageForm: json['dosage_form'] as String?,
      activeIngredient: json['active_ingredient'] as String?,
      matchedPharmacyProduct: json['matched_pharmacy_product'] as String?,
      matchConfidence:
          (json['match_confidence'] as num?)?.toDouble() ?? 0.9,
      source: json['source'] as String?,
    );
  }
}

@immutable
class LabAnalyteModel {
  const LabAnalyteModel({
    required this.name,
    this.nameAr,
    required this.value,
    this.unit = '',
    this.referenceRange = '',
    this.status = 'NORMAL',
  });

  final String name;
  final String? nameAr;
  final String value;
  final String unit;
  final String referenceRange;
  final String status; // "HIGH" | "LOW" | "NORMAL"

  bool get isHigh =>
      status.toUpperCase() == 'HIGH' || status.contains('مرتفع');
  bool get isLow =>
      status.toUpperCase() == 'LOW' || status.contains('منخفض');
  bool get isNormal => !isHigh && !isLow;

  factory LabAnalyteModel.fromJson(Map<String, dynamic> json) {
    final label =
        (json['name'] ?? json['test_name'] ?? json['label'] ?? json['analyte_key'] ?? '')
            .toString();
    final val = json['value'] ?? json['numeric_value'] ?? '';
    return LabAnalyteModel(
      name: label,
      nameAr: json['name_ar'] as String?,
      value: val.toString(),
      unit: (json['unit'] ?? '').toString(),
      referenceRange: (json['reference_range'] ?? '').toString(),
      status: (json['status'] ?? 'NORMAL').toString(),
    );
  }
}

@immutable
class ImageUploadModel {
  const ImageUploadModel({
    required this.id,
    required this.originalFilename,
    required this.modality,
    required this.stage1Confidence,
    required this.createdAt,
    this.stage1Features = const <String, dynamic>{},
    this.stage2Result = const <String, dynamic>{},
    this.radiologyResult,
    this.extractedText,
  });

  final int id;
  final String originalFilename;
  final String modality; // "Prescription" | "Lab_Report" | "Medical_Scan"
  final double stage1Confidence;
  final DateTime createdAt;
  final Map<String, dynamic> stage1Features;
  final Map<String, dynamic> stage2Result;
  final RadiologyResultModel? radiologyResult;
  final String? extractedText;

  String? get ocrEngine => stage2Result['ocr_engine'] as String?;

  String? get suggestedSpecialty {
    final s2 = stage2Result['suggested_specialty'] as String?;
    if (s2 != null && s2.isNotEmpty) return s2;
    return radiologyResult?.recommendedSpecialty;
  }

  String? get summaryAr => stage2Result['summary_ar'] as String?;
  String? get summaryEn => stage2Result['summary_en'] as String?;

  List<MedicationItemModel> get medications {
    final raw = stage2Result['medications'] ??
        stage2Result['detected_medications'] ??
        const <dynamic>[];
    if (raw is! List) return const <MedicationItemModel>[];
    return raw
        .whereType<Map<String, dynamic>>()
        .map(MedicationItemModel.fromJson)
        .toList(growable: false);
  }

  List<LabAnalyteModel> get analytes {
    final raw = stage2Result['analytes'] ??
        stage2Result['detected_tests'] ??
        stage2Result['lab_values'] ??
        const <dynamic>[];
    if (raw is! List) return const <LabAnalyteModel>[];
    return raw
        .whereType<Map<String, dynamic>>()
        .map(LabAnalyteModel.fromJson)
        .toList(growable: false);
  }

  List<String> get ocrLines {
    final rawList = stage2Result['raw_text'] ?? stage2Result['ocr_lines'];
    if (rawList is List && rawList.isNotEmpty) {
      return rawList
          .map((e) => e.toString().trim())
          .where((e) => e.isNotEmpty)
          .toList(growable: false);
    }
    final rawStr =
        (extractedText ?? stage2Result['extracted_text'] as String? ?? '')
            .trim();
    if (rawStr.isEmpty) return const <String>[];
    return rawStr
        .split(RegExp(r'\r?\n'))
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList(growable: false);
  }

  factory ImageUploadModel.fromJson(Map<String, dynamic> json) {
    final radRaw = json['radiology_result'] as Map<String, dynamic>?;
    return ImageUploadModel(
      id: (json['id'] as num?)?.toInt() ?? 0,
      originalFilename: json['original_filename'] as String? ?? '',
      modality: json['modality'] as String? ?? 'Unknown',
      stage1Confidence:
          (json['stage1_confidence'] as num?)?.toDouble() ?? 0.0,
      createdAt:
          DateTime.tryParse(json['created_at'] as String? ?? '') ??
              DateTime.now(),
      stage1Features: Map<String, dynamic>.from(
        json['stage1_features'] as Map<dynamic, dynamic>? ??
            const <String, dynamic>{},
      ),
      stage2Result: Map<String, dynamic>.from(
        json['stage2_result'] as Map<dynamic, dynamic>? ??
            const <String, dynamic>{},
      ),
      radiologyResult:
          radRaw != null ? RadiologyResultModel.fromJson(radRaw) : null,
      extractedText: json['extracted_text'] as String?,
    );
  }
}
