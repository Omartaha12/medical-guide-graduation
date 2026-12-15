import 'package:flutter/foundation.dart'
    show TargetPlatform, defaultTargetPlatform, kIsWeb;

/// Centralized API configuration supporting platform-specific loopback URLs
/// and optional build-time overrides via `--dart-define=API_BASE_URL=...`.
abstract final class ApiConfig {
  static const String _envBaseUrl = String.fromEnvironment('API_BASE_URL');

  static const String _androidEmulatorBaseUrl = 'http://10.0.2.2:8000/api/v1';
  static const String _localLoopbackBaseUrl = 'http://127.0.0.1:8000/api/v1';

  /// Resolves the FastAPI base URL without relying on `dart:io` so Web builds
  /// compile cleanly alongside Android, iOS, and Desktop targets.
  static String get baseUrl {
    if (_envBaseUrl.isNotEmpty) {
      return _envBaseUrl;
    }
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
      return _androidEmulatorBaseUrl;
    }
    return _localLoopbackBaseUrl;
  }

  static const Duration connectTimeout = Duration(seconds: 15);
  static const Duration receiveTimeout = Duration(seconds: 60);

  // System Health
  static const String healthPath = '/health';

  // Authentication Endpoints
  static const String loginPath = '/auth/login';
  static const String registerPath = '/auth/register';
  static const String demoPatientAuthPath = '/auth/demo/patient';
  static const String authMePath = '/auth/me';

  // Triage Endpoints
  static const String triageAssessmentsPath = '/assessments';
  static String triageFollowupPath(int id) => '/assessments/$id/followup';

  // Unified Diagnostics & Radiology Endpoints
  static const String imageAnalyzePath = '/images/analyze';
  static String imageAnalyzeSamplePath(String sampleType) =>
      '/images/analyze-sample/$sampleType';
  static const String imagesListPath = '/images';
  static const String radiologyAnalyzePath = '/images/radiology/analyze';

  // Healthcare Providers Endpoints
  static const String providersPath = '/providers';
  static const String providersNearbyPath = '/providers/nearby';
}
