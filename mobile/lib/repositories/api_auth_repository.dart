import 'package:dio/dio.dart';

import '../core/config/api_config.dart';
import '../core/network/api_client.dart';
import '../models/auth_model.dart';
import 'base_auth_repository.dart';

/// REST API implementation of [BaseAuthRepository] backed by FastAPI `/auth`.
class ApiAuthRepository implements BaseAuthRepository {
  ApiAuthRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<AuthModel> _authenticate(
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final response = await _apiClient.dio.post<Map<String, dynamic>>(
      path,
      data: body,
    );
    final payload = response.data ?? const <String, dynamic>{};
    final auth = AuthModel.fromJson(payload);
    await _apiClient.setToken(auth.accessToken);
    return auth;
  }

  @override
  Future<AuthModel> login({
    required String email,
    required String password,
  }) {
    return _authenticate(
      ApiConfig.loginPath,
      body: <String, dynamic>{
        'email': email.trim().toLowerCase(),
        'password': password,
      },
    );
  }

  @override
  Future<AuthModel> register({
    required String fullName,
    required String email,
    required String password,
  }) {
    return _authenticate(
      ApiConfig.registerPath,
      body: <String, dynamic>{
        'full_name': fullName.trim(),
        'email': email.trim().toLowerCase(),
        'password': password,
        'role': 'patient',
      },
    );
  }

  @override
  Future<AuthModel> loginDemoPatient() {
    return _authenticate(ApiConfig.demoPatientAuthPath);
  }

  @override
  Future<UserModel?> restoreSession() async {
    final storedToken = await _apiClient.loadPersistedToken();
    if (storedToken == null || storedToken.isEmpty) {
      return null;
    }

    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        ApiConfig.authMePath,
      );
      final payload = response.data;
      if (payload == null) return null;
      return UserModel.fromJson(payload);
    } on DioException catch (error) {
      if (error.response?.statusCode == 401) {
        await _apiClient.setToken(null);
        return null;
      }
      rethrow;
    }
  }

  @override
  Future<void> logout() async {
    await _apiClient.setToken(null);
  }
}
