import '../models/assessment_model.dart';

/// Strict OOP repository contract for symptom triage & clinical history.
abstract class BaseTriageRepository {
  Future<AssessmentModel> createAssessment({
    required String text,
    List<String>? confirmedSymptoms,
    List<String>? deniedSymptoms,
    double? patientLat,
    double? patientLng,
    Map<String, dynamic>? patientContext,
  });

  Future<AssessmentModel> submitFollowUp({
    required int assessmentId,
    required List<String> confirmedSymptoms,
    required List<String> deniedSymptoms,
    double? patientLat,
    double? patientLng,
    Map<String, dynamic>? patientContext,
  });

  Future<List<AssessmentModel>> listAssessments({
    int skip = 0,
    int limit = 50,
  });
}
