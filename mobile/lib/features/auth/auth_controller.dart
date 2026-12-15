import 'package:flutter/foundation.dart' show ChangeNotifier;

import '../../core/network/api_client.dart';
import '../../models/auth_model.dart';
import '../../repositories/base_auth_repository.dart';

/// State controller for authentication using strict OOP [BaseAuthRepository].
class AuthController extends ChangeNotifier {
  AuthController(this._authRepository);

  final BaseAuthRepository _authRepository;

  UserModel? _currentUser;
  bool _isLoading = false;
  bool _initialized = false;
  String? _errorMessage;

  UserModel? get currentUser => _currentUser;
  bool get isAuthenticated => _currentUser != null;
  bool get isLoading => _isLoading;
  bool get initialized => _initialized;
  String? get errorMessage => _errorMessage;

  Future<void> initialize() async {
    if (_initialized) return;
    _initialized = true;
    _isLoading = true;
    notifyListeners();

    try {
      _currentUser = await _authRepository.restoreSession();
      _errorMessage = null;
    } catch (_) {
      _currentUser = null;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> _runAuthAction(
    Future<AuthModel> Function() action, {
    required bool isArabic,
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final auth = await action();
      _currentUser = auth.user;
      return true;
    } catch (error) {
      _errorMessage = ApiClient.formatError(error, isArabic: isArabic);
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> login({
    required String email,
    required String password,
    bool isArabic = true,
  }) {
    return _runAuthAction(
      () => _authRepository.login(email: email, password: password),
      isArabic: isArabic,
    );
  }

  Future<bool> register({
    required String fullName,
    required String email,
    required String password,
    bool isArabic = true,
  }) {
    return _runAuthAction(
      () => _authRepository.register(
        fullName: fullName,
        email: email,
        password: password,
      ),
      isArabic: isArabic,
    );
  }

  Future<bool> loginDemoPatient({bool isArabic = true}) {
    return _runAuthAction(
      _authRepository.loginDemoPatient,
      isArabic: isArabic,
    );
  }

  Future<void> logout() async {
    await _authRepository.logout();
    _currentUser = null;
    _errorMessage = null;
    notifyListeners();
  }

  void clearError() {
    if (_errorMessage == null) return;
    _errorMessage = null;
    notifyListeners();
  }
}
