import '../models/provider_model.dart';

/// Strict OOP repository contract for healthcare providers and geolocation.
abstract class BaseProvidersRepository {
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
  });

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
  });
}
