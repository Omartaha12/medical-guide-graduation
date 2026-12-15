import 'package:flutter/foundation.dart' show immutable;

@immutable
class UserModel {
  const UserModel({
    required this.id,
    required this.fullName,
    required this.email,
    required this.role,
    required this.isDemo,
    this.createdAt,
  });

  final int id;
  final String fullName;
  final String email;
  final String role;
  final bool isDemo;
  final DateTime? createdAt;

  factory UserModel.fromJson(Map<String, dynamic> json) {
    final createdRaw = json['created_at'] as String?;
    return UserModel(
      id: (json['id'] as num?)?.toInt() ?? 0,
      fullName: json['full_name'] as String? ?? 'Demo Patient',
      email: json['email'] as String? ?? '',
      role: json['role'] as String? ?? 'patient',
      isDemo: json['is_demo'] as bool? ?? false,
      createdAt: createdRaw != null ? DateTime.tryParse(createdRaw) : null,
    );
  }

  Map<String, dynamic> toJson() => <String, dynamic>{
        'id': id,
        'full_name': fullName,
        'email': email,
        'role': role,
        'is_demo': isDemo,
        'created_at': createdAt?.toIso8601String(),
      };
}

@immutable
class AuthModel {
  const AuthModel({
    required this.accessToken,
    required this.tokenType,
    required this.user,
  });

  final String accessToken;
  final String tokenType;
  final UserModel user;

  factory AuthModel.fromJson(Map<String, dynamic> json) {
    final userJson =
        json['user'] as Map<String, dynamic>? ?? const <String, dynamic>{};
    return AuthModel(
      accessToken: json['access_token'] as String? ?? '',
      tokenType: json['token_type'] as String? ?? 'bearer',
      user: UserModel.fromJson(userJson),
    );
  }
}
