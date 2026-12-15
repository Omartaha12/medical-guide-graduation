import 'dart:typed_data';

import 'package:dio/dio.dart';

import '../core/config/api_config.dart';
import '../core/network/api_client.dart';
import '../models/image_analysis_model.dart';
import '../models/radiology_model.dart';
import 'base_radiology_repository.dart';

/// REST API implementation of [BaseRadiologyRepository].
/// Uses in-memory [MultipartFile.fromBytes] so uploads work seamlessly across
/// Android, iOS, Desktop, and Flutter Web (`chrome`).
class ApiRadiologyRepository implements BaseRadiologyRepository {
  ApiRadiologyRepository(this._apiClient);

  final ApiClient _apiClient;

  @override
  Future<RadiologyResultModel> analyzeScan({
    required Uint8List imageBytes,
    required String filename,
  }) async {
    final formData = FormData.fromMap(<String, dynamic>{
      'file': MultipartFile.fromBytes(
        imageBytes,
        filename: filename.isNotEmpty ? filename : 'scan.png',
      ),
    });

    final response = await _apiClient.dio.post<Map<String, dynamic>>(
      ApiConfig.radiologyAnalyzePath,
      data: formData,
    );

    final payload = response.data ?? const <String, dynamic>{};
    return RadiologyResultModel.fromJson(payload);
  }

  @override
  Future<ImageUploadModel> analyzeDocument({
    required Uint8List imageBytes,
    required String filename,
  }) async {
    final formData = FormData.fromMap(<String, dynamic>{
      'file': MultipartFile.fromBytes(
        imageBytes,
        filename: filename.isNotEmpty ? filename : 'document.png',
      ),
    });

    final response = await _apiClient.dio.post<Map<String, dynamic>>(
      ApiConfig.imageAnalyzePath,
      data: formData,
    );

    final payload = response.data ?? const <String, dynamic>{};
    return ImageUploadModel.fromJson(payload);
  }

  @override
  Future<ImageUploadModel> analyzeSample({
    required String sampleType,
  }) async {
    final response = await _apiClient.dio.post<Map<String, dynamic>>(
      ApiConfig.imageAnalyzeSamplePath(sampleType),
    );
    final payload = response.data ?? const <String, dynamic>{};
    return ImageUploadModel.fromJson(payload);
  }

  @override
  Future<List<ImageUploadModel>> listAnalyses({
    int skip = 0,
    int limit = 20,
  }) async {
    final response = await _apiClient.dio.get<List<dynamic>>(
      ApiConfig.imagesListPath,
      queryParameters: <String, dynamic>{
        'skip': skip,
        'limit': limit,
      },
    );
    final raw = response.data ?? const <dynamic>[];
    return raw
        .whereType<Map<String, dynamic>>()
        .map(ImageUploadModel.fromJson)
        .toList(growable: false);
  }
}
