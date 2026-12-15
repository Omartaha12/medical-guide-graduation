import '../core/config/api_config.dart';
import '../core/network/api_client.dart';
import '../models/assessment_model.dart';
import 'base_triage_repository.dart';

/// REST API implementation of [BaseTriageRepository].
class ApiTriageRepository implements BaseTriageRepository {
  ApiTriageRepository(this._apiClient);

  final ApiClient _apiClient;

  @override
  Future<AssessmentModel> createAssessment({
    required String text,
    List<String>? confirmedSymptoms,
    List<String>? deniedSymptoms,
    double? patientLat,
    double? patientLng,
    Map<String, dynamic>? patientContext,
  }) async {
    final body = <String, dynamic>{
      'text': text,
      'confirmed_symptoms': ?confirmedSymptoms,
      'denied_symptoms': ?deniedSymptoms,
      'patient_lat': ?patientLat,
      'patient_lng': ?patientLng,
      'patient_context': ?patientContext,
    };

    final response = await _apiClient.dio.post<Map<String, dynamic>>(
      ApiConfig.triageAssessmentsPath,
      data: body,
    );
    return AssessmentModel.fromJson(
      response.data ?? const <String, dynamic>{},
    );
  }

  @override
  Future<AssessmentModel> submitFollowUp({
    required int assessmentId,
    required List<String> confirmedSymptoms,
    required List<String> deniedSymptoms,
    double? patientLat,
    double? patientLng,
    Map<String, dynamic>? patientContext,
  }) async {
    final body = <String, dynamic>{
      'confirmed_symptoms': confirmedSymptoms,
      'denied_symptoms': deniedSymptoms,
      'patient_lat': ?patientLat,
      'patient_lng': ?patientLng,
      'patient_context': ?patientContext,
    };

    final response = await _apiClient.dio.post<Map<String, dynamic>>(
      ApiConfig.triageFollowupPath(assessmentId),
      data: body,
    );
    return AssessmentModel.fromJson(
      response.data ?? const <String, dynamic>{},
    );
  }

  @override
  Future<List<AssessmentModel>> listAssessments({
    int skip = 0,
    int limit = 50,
  }) async {
    final response = await _apiClient.dio.get<List<dynamic>>(
      ApiConfig.triageAssessmentsPath,
      queryParameters: <String, dynamic>{
        'skip': skip,
        'limit': limit,
      },
    );
    final raw = response.data ?? const <dynamic>[];
    return raw
        .whereType<Map<String, dynamic>>()
        .map(AssessmentModel.fromJson)
        .toList(growable: false);
  }
}
