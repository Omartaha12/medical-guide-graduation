import '../models/auth_model.dart';

/// Strict OOP repository contract for authentication operations.
abstract class BaseAuthRepository {
  Future<AuthModel> login({
    required String email,
    required String password,
  });

  Future<AuthModel> register({
    required String fullName,
    required String email,
    required String password,
  });

  Future<AuthModel> loginDemoPatient();
  Future<UserModel?> restoreSession();
  Future<void> logout();
}
