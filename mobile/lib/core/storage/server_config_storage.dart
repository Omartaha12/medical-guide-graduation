import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Strict OOP abstraction for persisting custom backend API server URLs.
abstract class BaseServerConfigStorage {
  Future<String?> getBaseUrl();
  Future<void> saveBaseUrl(String url);
  Future<void> clearBaseUrl();
}

/// Secure server URL storage backed by `FlutterSecureStorage` with an automatic
/// in-memory fallback for tests or restricted environments.
class SecureServerConfigStorage implements BaseServerConfigStorage {
  SecureServerConfigStorage({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage();

  static const String _serverUrlKey = 'mg_server_base_url';

  final FlutterSecureStorage _storage;
  String? _memoryFallback;

  @override
  Future<String?> getBaseUrl() async {
    try {
      final value = await _storage.read(key: _serverUrlKey);
      if (value != null && value.isNotEmpty) {
        _memoryFallback = value;
        return value;
      }
    } catch (_) {
      // Fallback safely to in-memory cache when platform plugin is unavailable.
    }
    return _memoryFallback;
  }

  @override
  Future<void> saveBaseUrl(String url) async {
    _memoryFallback = url;
    try {
      await _storage.write(key: _serverUrlKey, value: url);
    } catch (_) {
      // Ignored; memory fallback remains populated for active session.
    }
  }

  @override
  Future<void> clearBaseUrl() async {
    _memoryFallback = null;
    try {
      await _storage.delete(key: _serverUrlKey);
    } catch (_) {
      // Ignored safely.
    }
  }
}
