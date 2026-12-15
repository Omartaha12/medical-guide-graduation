import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/foundation.dart' show immutable;

@immutable
class RadiologyFindingModel {
  const RadiologyFindingModel({
    required this.pathology,
    required this.labelEn,
    required this.labelAr,
    required this.score,
    required this.confidenceLevel,
    required this.confidenceLevelAr,
    required this.positiveIndicator,
  });

  final String pathology;
  final String labelEn;
  final String labelAr;
  final double score;
  final String confidenceLevel;
  final String confidenceLevelAr;
  final bool positiveIndicator;

  factory RadiologyFindingModel.fromJson(Map<String, dynamic> json) {
    return RadiologyFindingModel(
      pathology: json['pathology'] as String? ?? '',
      labelEn: json['label_en'] as String? ?? '',
      labelAr: json['label_ar'] as String? ?? '',
      score: (json['score'] as num?)?.toDouble() ?? 0.0,
      confidenceLevel: json['confidence_level'] as String? ?? 'Low',
      confidenceLevelAr: json['confidence_level_ar'] as String? ?? 'منخفض',
      positiveIndicator: json['positive_indicator'] as bool? ?? false,
    );
  }
}

@immutable
class RadiologyResultModel {
  const RadiologyResultModel({
    required this.modality,
    required this.status,
    required this.confidence,
    required this.findings,
    required this.recommendedSpecialty,
    required this.homeCareTips,
    required this.homeCareTipsAr,
    required this.disclaimer,
    required this.disclaimerAr,
    this.gradcamBase64,
    this.gradcamTarget,
    this.specialistModel,
    this.inferenceTimeMs,
    this.summaryAr = '',
    this.summaryEn = '',
    this.overallTier = '',
    this.overallTierAr = '',
    this.urgencyHint = 'Normal',
    this.detectedScanCategory,
    this.detectedScanCategoryAr,
    this.stage1Router = const <String, dynamic>{},
    this.safetyAlerts = const <String>[],
  });

  final String modality;
  final String status;
  final double confidence;
  final List<RadiologyFindingModel> findings;
  final String? gradcamBase64;
  final String? gradcamTarget;
  final String recommendedSpecialty;
  final List<String> homeCareTips;
  final List<String> homeCareTipsAr;
  final String disclaimer;
  final String disclaimerAr;
  final String? specialistModel;
  final double? inferenceTimeMs;
  final String summaryAr;
  final String summaryEn;
  final String overallTier;
  final String overallTierAr;
  final String urgencyHint;
  final String? detectedScanCategory;
  final String? detectedScanCategoryAr;
  final Map<String, dynamic> stage1Router;
  final List<String> safetyAlerts;

  bool get isSupported =>
      status != 'not_available' && modality != 'unsupported';

  factory RadiologyResultModel.fromJson(Map<String, dynamic> json) {
    final rawFindings = json['findings'] as List<dynamic>? ?? const <dynamic>[];
    return RadiologyResultModel(
      modality: json['modality'] as String? ?? 'unsupported',
      status: json['status'] as String? ?? 'not_available',
      confidence: (json['confidence'] as num?)?.toDouble() ?? 0.0,
      findings: rawFindings
          .whereType<Map<String, dynamic>>()
          .map(RadiologyFindingModel.fromJson)
          .toList(growable: false),
      gradcamBase64: json['gradcam_base64'] as String?,
      gradcamTarget: json['gradcam_target'] as String?,
      recommendedSpecialty:
          json['recommended_specialty'] as String? ?? 'Internal Medicine',
      homeCareTips: List<String>.from(
        json['home_care_tips'] as List<dynamic>? ?? const <dynamic>[],
      ),
      homeCareTipsAr: List<String>.from(
        json['home_care_tips_ar'] as List<dynamic>? ?? const <dynamic>[],
      ),
      disclaimer: json['disclaimer'] as String? ?? '',
      disclaimerAr: json['disclaimer_ar'] as String? ?? '',
      specialistModel: json['specialist_model'] as String?,
      inferenceTimeMs: (json['inference_time_ms'] as num?)?.toDouble(),
      summaryAr: json['summary_ar'] as String? ?? '',
      summaryEn: json['summary_en'] as String? ?? '',
      overallTier: json['overall_tier'] as String? ?? '',
      overallTierAr: json['overall_tier_ar'] as String? ?? '',
      urgencyHint: json['urgency_hint'] as String? ?? 'Normal',
      detectedScanCategory: json['detected_scan_category'] as String?,
      detectedScanCategoryAr: json['detected_scan_category_ar'] as String?,
      stage1Router: Map<String, dynamic>.from(
        json['stage1_router'] as Map<dynamic, dynamic>? ??
            const <String, dynamic>{},
      ),
      safetyAlerts: List<String>.from(
        json['safety_alerts'] as List<dynamic>? ?? const <dynamic>[],
      ),
    );
  }

  /// Converts "data:image/png;base64,..." directly to bytes for Flutter Image.memory().
  Uint8List? decodeGradcamBytes() {
    final raw = gradcamBase64;
    if (raw == null || raw.isEmpty) return null;
    try {
      final clean = raw.contains(',') ? raw.split(',').last : raw;
      return base64Decode(clean.trim());
    } catch (_) {
      return null;
    }
  }
}
