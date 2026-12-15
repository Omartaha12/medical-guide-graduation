import 'dart:typed_data';

import '../models/image_analysis_model.dart';
import '../models/radiology_model.dart';

/// Strict OOP repository contract for unified diagnostics:
/// Multi-modality radiology + Prescription / Lab Report OCR.
abstract class BaseRadiologyRepository {
  Future<RadiologyResultModel> analyzeScan({
    required Uint8List imageBytes,
    required String filename,
  });

  Future<ImageUploadModel> analyzeDocument({
    required Uint8List imageBytes,
    required String filename,
  });

  Future<ImageUploadModel> analyzeSample({
    required String sampleType,
  });

  Future<List<ImageUploadModel>> listAnalyses({
    int skip = 0,
    int limit = 20,
  });
}
