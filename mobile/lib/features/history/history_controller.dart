import 'package:flutter/foundation.dart' show ChangeNotifier;

import '../../core/network/api_client.dart';
import '../../models/assessment_model.dart';
import '../../models/image_analysis_model.dart';
import '../../repositories/base_radiology_repository.dart';
import '../../repositories/base_triage_repository.dart';

/// State controller for the Patient History & Account tab.
class HistoryController extends ChangeNotifier {
  HistoryController({
    required this.triageRepository,
    required this.radiologyRepository,
  });

  final BaseTriageRepository triageRepository;
  final BaseRadiologyRepository radiologyRepository;

  List<AssessmentModel> _assessments = const <AssessmentModel>[];
  List<ImageUploadModel> _images = const <ImageUploadModel>[];
  bool _isLoading = false;
  String? _errorMessage;

  List<AssessmentModel> get assessments => _assessments;
  List<ImageUploadModel> get images => _images;
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  Future<void> refreshHistory({
    required bool isAuthenticated,
    bool isArabic = true,
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final fetchedImages = await radiologyRepository.listAnalyses(limit: 20);
      List<AssessmentModel> fetchedAssessments = const <AssessmentModel>[];
      if (isAuthenticated) {
        fetchedAssessments = await triageRepository.listAssessments(limit: 30);
      }

      _images = fetchedImages;
      _assessments = fetchedAssessments;
    } catch (error) {
      _errorMessage = ApiClient.formatError(error, isArabic: isArabic);
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
