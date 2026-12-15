import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Abstraction for persisting JWT tokens and user language preferences.
abstract class BaseTokenStorage {
  Future<String?> readToken();
  Future<void> saveToken(String token);
  Future<void> clearToken();

  Future<String?> readLanguage();
  Future<void> saveLanguage(String languageCode);
}

/// Secure storage implementation backed by `FlutterSecureStorage` with an
/// automatic in-memory fallback for tests or restricted browser environments.
class SecureTokenStorage implements BaseTokenStorage {
  SecureTokenStorage({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage();

  static const String _tokenKey = 'mg_access_token';
  static const String _langKey = 'mg_language';

  final FlutterSecureStorage _storage;
  final Map<String, String> _memoryFallback = <String, String>{};

  @override
  Future<String?> readToken() async {
    try {
      final value = await _storage.read(key: _tokenKey);
      if (value != null) {
        _memoryFallback[_tokenKey] = value;
        return value;
      }
    } catch (_) {
      // Fallback safely to in-memory cache when platform plugin is unavailable.
    }
    return _memoryFallback[_tokenKey];
  }

  @override
  Future<void> saveToken(String token) async {
    _memoryFallback[_tokenKey] = token;
    try {
      await _storage.write(key: _tokenKey, value: token);
    } catch (_) {
      // Ignored; memory fallback remains populated for current session.
    }
  }

  @override
  Future<void> clearToken() async {
    _memoryFallback.remove(_tokenKey);
    try {
      await _storage.delete(key: _tokenKey);
    } catch (_) {
      // Ignored; memory fallback is already cleared.
    }
  }

  @override
  Future<String?> readLanguage() async {
    try {
      final value = await _storage.read(key: _langKey);
      if (value != null) {
        _memoryFallback[_langKey] = value;
        return value;
      }
    } catch (_) {
      // Fallback safely to in-memory cache.
    }
    return _memoryFallback[_langKey];
  }

  @override
  Future<void> saveLanguage(String languageCode) async {
    _memoryFallback[_langKey] = languageCode;
    try {
      await _storage.write(key: _langKey, value: languageCode);
    } catch (_) {
      // Ignored safely.
    }
  }
}
