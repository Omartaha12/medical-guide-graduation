import '../core/config/api_config.dart';
import '../core/network/api_client.dart';
import '../models/provider_model.dart';
import 'base_providers_repository.dart';

/// REST API implementation of [BaseProvidersRepository].
class ApiProvidersRepository implements BaseProvidersRepository {
  ApiProvidersRepository(this._apiClient);

  final ApiClient _apiClient;

  @override
  Future<List<ProviderModel>> listProviders({
    String? specialty,
    String? city,
    String? providerType,
    bool? isEmergency,
    String? search,
    double? lat,
    double? lng,
    bool includeLiveMap = true,
    int limit = 60,
  }) async {
    final params = <String, dynamic>{
      if (specialty != null && specialty.isNotEmpty) 'specialty': specialty,
      if (city != null && city.isNotEmpty) 'city': city,
      if (providerType != null && providerType.isNotEmpty)
        'provider_type': providerType,
      'is_emergency': ?isEmergency,
      if (search != null && search.trim().isNotEmpty) 'search': search.trim(),
      'lat': ?lat,
      'lng': ?lng,
      'include_live_map': includeLiveMap,
      'limit': limit,
    };

    final response = await _apiClient.dio.get<List<dynamic>>(
      ApiConfig.providersPath,
      queryParameters: params,
    );
    final raw = response.data ?? const <dynamic>[];
    return raw
        .whereType<Map<String, dynamic>>()
        .map(ProviderModel.fromJson)
        .toList(growable: false);
  }

  @override
  Future<List<ProviderModel>> getNearbyProviders({
    required double lat,
    required double lng,
    String? specialty,
    String? city,
    String? providerType,
    bool? isEmergency,
    double radiusKm = 15.0,
    int limit = 20,
    bool includeLiveMap = true,
  }) async {
    final params = <String, dynamic>{
      'lat': lat,
      'lng': lng,
      if (specialty != null && specialty.isNotEmpty) 'specialty': specialty,
      if (city != null && city.isNotEmpty) 'city': city,
      if (providerType != null && providerType.isNotEmpty)
        'provider_type': providerType,
      'is_emergency': ?isEmergency,
      'radius_km': radiusKm,
      'limit': limit,
      'include_live_map': includeLiveMap,
    };

    final response = await _apiClient.dio.get<List<dynamic>>(
      ApiConfig.providersNearbyPath,
      queryParameters: params,
    );
    final raw = response.data ?? const <dynamic>[];
    return raw
        .whereType<Map<String, dynamic>>()
        .map(ProviderModel.fromJson)
        .toList(growable: false);
  }
}
