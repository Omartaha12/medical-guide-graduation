import 'package:shared_preferences/shared_preferences.dart';

/// Abstraction for persisting Light/Dark theme preference cleanly.
abstract class BaseThemeStorage {
  Future<bool?> readIsDarkMode();
  Future<void> saveIsDarkMode(bool isDark);
}

class SharedPrefsThemeStorage implements BaseThemeStorage {
  static const String _themeModeKey = 'ebn_el_nil_is_dark_mode';

  bool? _memoryFallback;

  @override
  Future<bool?> readIsDarkMode() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      return prefs.getBool(_themeModeKey) ?? _memoryFallback;
    } catch (_) {
      return _memoryFallback;
    }
  }

  @override
  Future<void> saveIsDarkMode(bool isDark) async {
    _memoryFallback = isDark;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool(_themeModeKey, isDark);
    } catch (_) {
      // Safe fallback when plugin channel is unavailable (tests/headless).
    }
  }
}
