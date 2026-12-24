import 'package:material_ui/material_ui.dart';

import '../storage/theme_storage.dart';

/// Persisted Day/Night theme state controller backed by [BaseThemeStorage].
class ThemeController extends ChangeNotifier {
  ThemeController(this._storage);

  final BaseThemeStorage _storage;

  bool _isDark = false;
  bool _initialized = false;

  bool get isDark => _isDark;
  bool get initialized => _initialized;
  ThemeMode get themeMode => _isDark ? ThemeMode.dark : ThemeMode.light;

  Future<void> load() async {
    if (_initialized) return;
    final saved = await _storage.readIsDarkMode();
    if (saved != null) {
      _isDark = saved;
    }
    _initialized = true;
    notifyListeners();
  }

  Future<void> toggleTheme() async {
    await setDarkMode(!_isDark);
  }

  Future<void> setDarkMode(bool isDark) async {
    _isDark = isDark;
    notifyListeners();
    await _storage.saveIsDarkMode(isDark);
  }
}
