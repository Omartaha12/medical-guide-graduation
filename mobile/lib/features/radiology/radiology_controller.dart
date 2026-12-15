import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/foundation.dart' show ChangeNotifier;

import '../../core/network/api_client.dart';
import '../../models/image_analysis_model.dart';
import '../../models/radiology_model.dart';
import '../../repositories/base_radiology_repository.dart';

enum DiagnosticMode {
  radiology,
  prescription,
  labReport,
}

enum RadiologyViewMode {
  gradcam,
  original,
  sideBySide,
}

enum AnalysisProgressStage {
  idle,
  routing,
  analyzing,
}

/// Unified diagnostics state controller for Radiology, Prescriptions, and Lab Reports
/// backed by [BaseRadiologyRepository].
class RadiologyController extends ChangeNotifier {
  RadiologyController(this._radiologyRepository);

  final BaseRadiologyRepository _radiologyRepository;

  DiagnosticMode _activeMode = DiagnosticMode.radiology;
  Uint8List? _selectedImageBytes;
  String? _selectedFilename;
  RadiologyResultModel? _result;
  ImageUploadModel? _documentResult;
  Uint8List? _cachedGradcamBytes;
  RadiologyViewMode _viewMode = RadiologyViewMode.gradcam;
  bool _isAnalyzing = false;
  AnalysisProgressStage _progressStage = AnalysisProgressStage.idle;
  String? _errorMessage;
  Timer? _stageTimer;

  DiagnosticMode get activeMode => _activeMode;
  Uint8List? get selectedImageBytes => _selectedImageBytes;
  String? get selectedFilename => _selectedFilename;
  RadiologyResultModel? get result => _result;
  ImageUploadModel? get documentResult => _documentResult;
  Uint8List? get gradcamBytes => _cachedGradcamBytes;
  RadiologyViewMode get viewMode => _viewMode;
  bool get showGradcam => _viewMode == RadiologyViewMode.gradcam;
  bool get isAnalyzing => _isAnalyzing;
  AnalysisProgressStage get progressStage => _progressStage;
  String? get errorMessage => _errorMessage;

  @override
  void dispose() {
    _stageTimer?.cancel();
    super.dispose();
  }

  void _startProgressStageTimer() {
    _stageTimer?.cancel();
    _progressStage = AnalysisProgressStage.routing;
    _stageTimer = Timer(const Duration(milliseconds: 650), () {
      if (_isAnalyzing) {
        _progressStage = AnalysisProgressStage.analyzing;
        notifyListeners();
      }
    });
  }

  void _stopProgressStageTimer() {
    _stageTimer?.cancel();
    _stageTimer = null;
    _progressStage = AnalysisProgressStage.idle;
  }

  void setDiagnosticMode(DiagnosticMode mode) {
    if (_activeMode == mode) return;
    _activeMode = mode;
    _errorMessage = null;
    notifyListeners();
  }

  void setViewMode(RadiologyViewMode mode) {
    if (_viewMode == mode) return;
    _viewMode = mode;
    notifyListeners();
  }

  void setShowGradcam(bool value) {
    setViewMode(value ? RadiologyViewMode.gradcam : RadiologyViewMode.original);
  }

  Future<void> analyzeBytesForActiveMode({
    required Uint8List imageBytes,
    required String filename,
    bool isArabic = true,
  }) async {
    _selectedImageBytes = imageBytes;
    _selectedFilename = filename;
    _isAnalyzing = true;
    _errorMessage = null;
    _result = null;
    _documentResult = null;
    _cachedGradcamBytes = null;
    _startProgressStageTimer();
    notifyListeners();

    try {
      if (_activeMode == DiagnosticMode.radiology) {
        final rad = await _radiologyRepository.analyzeScan(
          imageBytes: imageBytes,
          filename: filename,
        );
        _result = rad;
        _cachedGradcamBytes = rad.decodeGradcamBytes();
        _viewMode = _cachedGradcamBytes != null
            ? RadiologyViewMode.gradcam
            : RadiologyViewMode.original;
      } else {
        final doc = await _radiologyRepository.analyzeDocument(
          imageBytes: imageBytes,
          filename: filename,
        );
        _documentResult = doc;
      }
    } catch (error) {
      _errorMessage = ApiClient.formatError(error, isArabic: isArabic);
    } finally {
      _isAnalyzing = false;
      _stopProgressStageTimer();
      notifyListeners();
    }
  }

  /// Backward-compatible helper delegating to [analyzeBytesForActiveMode].
  Future<void> analyzeScanBytes({
    required Uint8List imageBytes,
    required String filename,
    bool isArabic = true,
  }) {
    _activeMode = DiagnosticMode.radiology;
    return analyzeBytesForActiveMode(
      imageBytes: imageBytes,
      filename: filename,
      isArabic: isArabic,
    );
  }

  Future<void> analyzeSampleForMode(
    DiagnosticMode mode, {
    bool isArabic = true,
  }) async {
    _activeMode = mode;
    _isAnalyzing = true;
    _errorMessage = null;
    _result = null;
    _documentResult = null;
    _cachedGradcamBytes = null;
    _selectedImageBytes = null;
    _startProgressStageTimer();
    notifyListeners();

    final sampleType = switch (mode) {
      DiagnosticMode.radiology => 'medical_scan',
      DiagnosticMode.prescription => 'prescription',
      DiagnosticMode.labReport => 'lab_report',
    };

    try {
      final upload =
          await _radiologyRepository.analyzeSample(sampleType: sampleType);
      _selectedFilename = upload.originalFilename;

      if (mode == DiagnosticMode.radiology && upload.radiologyResult != null) {
        _result = upload.radiologyResult;
        _cachedGradcamBytes = upload.radiologyResult!.decodeGradcamBytes();
        _viewMode = _cachedGradcamBytes != null
            ? RadiologyViewMode.gradcam
            : RadiologyViewMode.original;
      } else {
        _documentResult = upload;
        if (upload.radiologyResult != null) {
          _result = upload.radiologyResult;
          _cachedGradcamBytes = upload.radiologyResult!.decodeGradcamBytes();
        }
      }
    } catch (error) {
      _errorMessage = ApiClient.formatError(error, isArabic: isArabic);
    } finally {
      _isAnalyzing = false;
      _stopProgressStageTimer();
      notifyListeners();
    }
  }

  void reset() {
    _selectedImageBytes = null;
    _selectedFilename = null;
    _result = null;
    _documentResult = null;
    _cachedGradcamBytes = null;
    _viewMode = RadiologyViewMode.gradcam;
    _isAnalyzing = false;
    _stopProgressStageTimer();
    _errorMessage = null;
    notifyListeners();
  }
}
