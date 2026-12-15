import 'package:dio/dio.dart';

import '../config/api_config.dart';
import '../storage/server_config_storage.dart';
import '../storage/token_storage.dart';

/// HTTP client wrapping `Dio` with Bearer JWT authentication, bilingual
/// `Accept-Language` header injection, and runtime Server URL override support.
class ApiClient {
  ApiClient({
    required this.tokenStorage,
    BaseServerConfigStorage? serverConfigStorage,
    Dio? dio,
    String initialLanguage = 'ar',
  })  : _serverConfigStorage =
            serverConfigStorage ?? SecureServerConfigStorage(),
        _language = initialLanguage,
        _currentBaseUrl = ApiConfig.baseUrl,
        _dio = dio ??
            Dio(
              BaseOptions(
                baseUrl: ApiConfig.baseUrl,
                connectTimeout: ApiConfig.connectTimeout,
                receiveTimeout: ApiConfig.receiveTimeout,
                headers: const <String, dynamic>{
                  'Accept': 'application/json',
                },
              ),
            ) {
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          options.headers['Accept-Language'] = _language;
          final token = _accessToken;
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
      ),
    );
  }

  final BaseTokenStorage tokenStorage;
  final BaseServerConfigStorage _serverConfigStorage;
  final Dio _dio;

  String? _accessToken;
  String _language;
  String _currentBaseUrl;

  Dio get dio => _dio;
  String? get accessToken => _accessToken;
  String get language => _language;
  String get baseUrl => _currentBaseUrl;
  bool get hasCustomBaseUrl => _currentBaseUrl != ApiConfig.baseUrl;
  bool get hasToken => _accessToken != null && _accessToken!.isNotEmpty;

  /// Validates and normalizes an incoming HTTP/HTTPS server URL.
  static String? normalizeUrl(String raw) {
    final trimmed = raw.trim().replaceAll(RegExp(r'/+$'), '');
    if (trimmed.isEmpty) return null;
    final uri = Uri.tryParse(trimmed);
    if (uri == null ||
        !(uri.scheme == 'http' || uri.scheme == 'https') ||
        uri.host.isEmpty) {
      return null;
    }
    return trimmed;
  }

  Future<String> loadPersistedBaseUrl() async {
    final stored = await _serverConfigStorage.getBaseUrl();
    final normalized = stored != null ? normalizeUrl(stored) : null;
    if (normalized != null) {
      _currentBaseUrl = normalized;
      _dio.options.baseUrl = normalized;
    }
    return _currentBaseUrl;
  }

  Future<void> updateBaseUrl(String rawUrl) async {
    final normalized = normalizeUrl(rawUrl);
    if (normalized == null) {
      throw const FormatException('Invalid HTTP/HTTPS server URL.');
    }
    _currentBaseUrl = normalized;
    _dio.options.baseUrl = normalized;
    await _serverConfigStorage.saveBaseUrl(normalized);
  }

  Future<void> resetBaseUrl() async {
    _currentBaseUrl = ApiConfig.baseUrl;
    _dio.options.baseUrl = _currentBaseUrl;
    await _serverConfigStorage.clearBaseUrl();
  }

  Future<String?> loadPersistedToken() async {
    _accessToken = await tokenStorage.readToken();
    return _accessToken;
  }

  Future<void> setToken(String? token) async {
    _accessToken = token;
    if (token == null || token.isEmpty) {
      await tokenStorage.clearToken();
    } else {
      await tokenStorage.saveToken(token);
    }
  }

  Future<String> loadPersistedLanguage() async {
    final stored = await tokenStorage.readLanguage();
    if (stored == 'en') {
      _language = 'en';
    } else if (stored == 'ar') {
      _language = 'ar';
    }
    return _language;
  }

  Future<void> setLanguage(String languageCode) async {
    _language = languageCode == 'en' ? 'en' : 'ar';
    await tokenStorage.saveLanguage(_language);
  }

  /// Lightweight health check against `GET /health` returning true when reachable.
  Future<bool> checkHealth() async {
    try {
      final response = await _dio.get<dynamic>(
        ApiConfig.healthPath,
        options: Options(
          sendTimeout: const Duration(seconds: 4),
          receiveTimeout: const Duration(seconds: 4),
        ),
      );
      return (response.statusCode ?? 0) >= 200 &&
          (response.statusCode ?? 0) < 300;
    } catch (_) {
      return false;
    }
  }

  /// Extracts a user-friendly localized error message from Dio/network errors.
  static String formatError(
    Object error, {
    required bool isArabic,
    String? activeBaseUrl,
  }) {
    if (error is DioException) {
      final statusCode = error.response?.statusCode;
      final data = error.response?.data;
      if (data is Map<String, dynamic> && data['detail'] != null) {
        final detail = data['detail'].toString();
        if (statusCode == 401) {
          return isArabic
              ? 'انتهت الجلسة أو يلزم تسجيل الدخول التجريبي أولاً.'
              : 'Authentication required. Please sign in with Demo Patient first.';
        }
        return detail;
      }
      if (error.type == DioExceptionType.connectionError ||
          error.type == DioExceptionType.connectionTimeout) {
        final target = activeBaseUrl ?? ApiConfig.baseUrl;
        return isArabic
            ? 'تعذر الاتصال بالخادم ($target). تأكد من تشغيل FastAPI.'
            : 'Unable to connect to backend ($target). Verify FastAPI is running.';
      }
      if (error.type == DioExceptionType.receiveTimeout) {
        return isArabic
            ? 'استغرق التحليل وقتاً أطول من المتوقع. يرجى المحاولة مرة أخرى.'
            : 'Analysis timed out while waiting for the model. Please retry.';
      }
      return error.message ??
          (isArabic ? 'حدث خطأ في الاتصال بالخادم.' : 'Network request failed.');
    }
    return error.toString();
  }
}
