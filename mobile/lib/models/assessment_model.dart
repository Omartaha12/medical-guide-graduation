import 'package:flutter/foundation.dart' show immutable;

import 'provider_model.dart';

@immutable
class FollowUpQuestionModel {
  const FollowUpQuestionModel({
    required this.symptom,
    this.symptomAr,
    this.symptomEn,
    this.questionAr,
    this.questionEn,
  });

  final String symptom;
  final String? symptomAr;
  final String? symptomEn;
  final String? questionAr;
  final String? questionEn;

  String localizedQuestion({required bool isArabic}) {
    if (isArabic) {
      if ((questionAr ?? '').trim().isNotEmpty) return questionAr!;
      final label = (symptomAr ?? symptom).trim();
      return 'هل تعاني من $label؟';
    }
    if ((questionEn ?? '').trim().isNotEmpty) return questionEn!;
    final label = (symptomEn ?? symptom).replaceAll('_', ' ').trim();
    return 'Are you experiencing $label?';
  }

  factory FollowUpQuestionModel.fromJson(Map<String, dynamic> json) {
    return FollowUpQuestionModel(
      symptom: json['symptom'] as String? ?? '',
      symptomAr: json['symptom_ar'] as String?,
      symptomEn: json['symptom_en'] as String?,
      questionAr: json['question_ar'] as String?,
      questionEn: json['question_en'] as String?,
    );
  }
}

@immutable
class DiseaseCandidateModel {
  const DiseaseCandidateModel({
    required this.disease,
    this.diseaseEn,
    this.diseaseAr,
    this.canonicalName,
    this.nameAr,
    this.specialty,
    this.specialtyAr,
    this.urgency,
    this.urgencyAr,
    this.confidenceLevel,
    this.confidenceLevelAr,
  });

  final String disease;
  final String? diseaseEn;
  final String? diseaseAr;
  final String? canonicalName;
  final String? nameAr;
  final String? specialty;
  final String? specialtyAr;
  final String? urgency;
  final String? urgencyAr;
  final String? confidenceLevel;
  final String? confidenceLevelAr;

  String localizedName({required bool isArabic}) {
    if (isArabic) {
      return diseaseAr ?? nameAr ?? disease;
    }
    return diseaseEn ?? canonicalName ?? disease;
  }

  factory DiseaseCandidateModel.fromJson(Map<String, dynamic> json) {
    return DiseaseCandidateModel(
      disease: json['disease'] as String? ?? '',
      diseaseEn: json['disease_en'] as String?,
      diseaseAr: json['disease_ar'] as String?,
      canonicalName: json['canonical_name'] as String?,
      nameAr: json['name_ar'] as String?,
      specialty: json['specialty'] as String?,
      specialtyAr: json['specialty_ar'] as String?,
      urgency: json['urgency'] as String?,
      urgencyAr: json['urgency_ar'] as String?,
      confidenceLevel: json['confidence_level'] as String?,
      confidenceLevelAr: json['confidence_level_ar'] as String?,
    );
  }
}

@immutable
class AssessmentModel {
  const AssessmentModel({
    required this.id,
    required this.rawText,
    required this.status,
    required this.createdAt,
    this.extractedSymptoms = const <String>[],
    this.extractedSymptomsAr = const <String>[],
    this.confirmedSymptoms = const <String>[],
    this.confirmedSymptomsAr = const <String>[],
    this.deniedSymptoms = const <String>[],
    this.conceptCount = 0,
    this.isPediatric = false,
    this.modelName = 'MultinomialNB',
    this.top1Disease,
    this.top1DiseaseEn,
    this.top1DiseaseAr,
    this.top1NameAr,
    this.top3Diseases = const <DiseaseCandidateModel>[],
    this.confidenceLevel,
    this.confidenceLevelAr,
    this.specialty,
    this.specialtyDisplay,
    this.specialtyDisplayAr,
    this.specialtyAr,
    this.urgency,
    this.urgencyAr,
    this.isEmergency = false,
    this.emergencyInstructions,
    this.description,
    this.descriptionEn,
    this.descriptionAr,
    this.precautions = const <String>[],
    this.precautionsEn = const <String>[],
    this.precautionsAr = const <String>[],
    this.homeCareTips = const <String>[],
    this.homeCareTipsEn = const <String>[],
    this.homeCareTipsAr = const <String>[],
    this.watchOutSigns = const <String>[],
    this.watchOutSignsEn = const <String>[],
    this.watchOutSignsAr = const <String>[],
    this.followUpQuestions = const <FollowUpQuestionModel>[],
    this.recommendedProviders = const <ProviderModel>[],
  });

  final int id;
  final String rawText;
  final String status;
  final DateTime createdAt;
  final List<String> extractedSymptoms;
  final List<String> extractedSymptomsAr;
  final List<String> confirmedSymptoms;
  final List<String> confirmedSymptomsAr;
  final List<String> deniedSymptoms;
  final int conceptCount;
  final bool isPediatric;
  final String? modelName;
  final String? top1Disease;
  final String? top1DiseaseEn;
  final String? top1DiseaseAr;
  final String? top1NameAr;
  final List<DiseaseCandidateModel> top3Diseases;
  final String? confidenceLevel;
  final String? confidenceLevelAr;
  final String? specialty;
  final String? specialtyDisplay;
  final String? specialtyDisplayAr;
  final String? specialtyAr;
  final String? urgency;
  final String? urgencyAr;
  final bool isEmergency;
  final String? emergencyInstructions;
  final String? description;
  final String? descriptionEn;
  final String? descriptionAr;
  final List<String> precautions;
  final List<String> precautionsEn;
  final List<String> precautionsAr;
  final List<String> homeCareTips;
  final List<String> homeCareTipsEn;
  final List<String> homeCareTipsAr;
  final List<String> watchOutSigns;
  final List<String> watchOutSignsEn;
  final List<String> watchOutSignsAr;
  final List<FollowUpQuestionModel> followUpQuestions;
  final List<ProviderModel> recommendedProviders;

  bool get isCriticalEmergency =>
      isEmergency ||
      status == 'emergency_alert' ||
      (urgency ?? '').toLowerCase().contains('emergency') ||
      (urgencyAr ?? '').contains('طوارئ');

  bool get isUrgent =>
      !isCriticalEmergency &&
      ((urgency ?? '').toLowerCase().contains('important') ||
          (urgencyAr ?? '').contains('عاجل'));

  List<String> localizedPrecautions({required bool isArabic}) {
    if (isArabic) {
      return precautionsAr.isNotEmpty ? precautionsAr : precautions;
    }
    return precautionsEn.isNotEmpty ? precautionsEn : precautions;
  }

  List<String> localizedHomeCareTips({required bool isArabic}) {
    if (isCriticalEmergency) return const <String>[];
    if (isArabic) {
      if (homeCareTipsAr.isNotEmpty) return homeCareTipsAr;
      return homeCareTips;
    }
    if (homeCareTipsEn.isNotEmpty) return homeCareTipsEn;
    return homeCareTips;
  }

  List<String> localizedWatchOutSigns({required bool isArabic}) {
    if (isCriticalEmergency) return const <String>[];
    if (isArabic) {
      return watchOutSignsAr.isNotEmpty ? watchOutSignsAr : watchOutSigns;
    }
    return watchOutSignsEn.isNotEmpty ? watchOutSignsEn : watchOutSigns;
  }

  static List<String> _toStringList(dynamic raw) {
    if (raw is! List) return const <String>[];
    return raw.map((e) => e.toString()).toList(growable: false);
  }

  factory AssessmentModel.fromJson(Map<String, dynamic> json) {
    final top3Raw = json['top3_diseases'] as List<dynamic>? ?? const <dynamic>[];
    final followRaw =
        json['follow_up_questions'] as List<dynamic>? ?? const <dynamic>[];
    final providersRaw =
        json['recommended_providers'] as List<dynamic>? ?? const <dynamic>[];

    return AssessmentModel(
      id: (json['id'] as num?)?.toInt() ?? 0,
      rawText: json['raw_text'] as String? ?? '',
      status: json['status'] as String? ?? 'success',
      createdAt:
          DateTime.tryParse(json['created_at'] as String? ?? '') ??
              DateTime.now(),
      extractedSymptoms: _toStringList(json['extracted_symptoms']),
      extractedSymptomsAr: _toStringList(json['extracted_symptoms_ar']),
      confirmedSymptoms: _toStringList(json['confirmed_symptoms']),
      confirmedSymptomsAr: _toStringList(json['confirmed_symptoms_ar']),
      deniedSymptoms: _toStringList(json['denied_symptoms']),
      conceptCount: (json['concept_count'] as num?)?.toInt() ?? 0,
      isPediatric: json['is_pediatric'] as bool? ?? false,
      modelName: json['model_name'] as String?,
      top1Disease: json['top1_disease'] as String?,
      top1DiseaseEn: json['top1_disease_en'] as String?,
      top1DiseaseAr: json['top1_disease_ar'] as String?,
      top1NameAr: json['top1_name_ar'] as String?,
      top3Diseases: top3Raw
          .whereType<Map<String, dynamic>>()
          .map(DiseaseCandidateModel.fromJson)
          .toList(growable: false),
      confidenceLevel: json['confidence_level'] as String?,
      confidenceLevelAr: json['confidence_level_ar'] as String?,
      specialty: json['specialty'] as String?,
      specialtyDisplay: json['specialty_display'] as String?,
      specialtyDisplayAr: json['specialty_display_ar'] as String?,
      specialtyAr: json['specialty_ar'] as String?,
      urgency: json['urgency'] as String?,
      urgencyAr: json['urgency_ar'] as String?,
      isEmergency: json['is_emergency'] as bool? ?? false,
      emergencyInstructions: json['emergency_instructions'] as String?,
      description: json['description'] as String?,
      descriptionEn: json['description_en'] as String?,
      descriptionAr: json['description_ar'] as String?,
      precautions: _toStringList(json['precautions']),
      precautionsEn: _toStringList(json['precautions_en']),
      precautionsAr: _toStringList(json['precautions_ar']),
      homeCareTips: _toStringList(json['home_care_tips']),
      homeCareTipsEn: _toStringList(json['home_care_tips_en']),
      homeCareTipsAr: _toStringList(json['home_care_tips_ar']),
      watchOutSigns: _toStringList(json['watch_out_signs']),
      watchOutSignsEn: _toStringList(json['watch_out_signs_en']),
      watchOutSignsAr: _toStringList(json['watch_out_signs_ar']),
      followUpQuestions: followRaw
          .whereType<Map<String, dynamic>>()
          .map(FollowUpQuestionModel.fromJson)
          .toList(growable: false),
      recommendedProviders: providersRaw
          .whereType<Map<String, dynamic>>()
          .map(ProviderModel.fromJson)
          .toList(growable: false),
    );
  }
}
