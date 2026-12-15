import 'package:flutter/foundation.dart' show ChangeNotifier;
import 'package:geolocator/geolocator.dart';

import '../../core/network/api_client.dart';
import '../../core/utils/clinical_labels.dart';
import '../../models/provider_model.dart';
import '../../repositories/base_providers_repository.dart';

/// State controller for the Healthcare Providers directory using [BaseProvidersRepository].
class ProvidersController extends ChangeNotifier {
  ProvidersController(this._providersRepository);

  final BaseProvidersRepository _providersRepository;

  List<ProviderModel> _providers = const <ProviderModel>[];
  String _selectedSpecialty = 'All';
  String _selectedCity = 'all';
  String _providerType = 'all';
  bool _emergencyOnly = false;
  String _searchQuery = '';
  double? _patientLat;
  double? _patientLng;
  bool _isLoading = false;
  bool _gpsLoading = false;
  bool _hasLoadedOnce = false;
  String? _errorMessage;

  List<ProviderModel> get providers => _providers;
  String get selectedSpecialty => _selectedSpecialty;
  String get selectedCity => _selectedCity;
  String get providerType => _providerType;
  bool get emergencyOnly => _emergencyOnly;
  String get searchQuery => _searchQuery;
  double? get patientLat => _patientLat;
  double? get patientLng => _patientLng;
  bool get hasCoordinates => _patientLat != null && _patientLng != null;
  bool get isLoading => _isLoading;
  bool get gpsLoading => _gpsLoading;
  bool get hasLoadedOnce => _hasLoadedOnce;
  String? get errorMessage => _errorMessage;

  Future<void> ensureInitialized({bool isArabic = true}) async {
    if (_hasLoadedOnce || _isLoading) return;
    await loadProviders(isArabic: isArabic);
  }

  Future<void> loadProviders({bool isArabic = true}) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final activeSpec =
          _selectedSpecialty == 'All' || _selectedSpecialty.isEmpty
              ? null
              : _selectedSpecialty;
      final activeCity = _selectedCity == 'all' ? null : _selectedCity;
      final activeType = _providerType == 'all' ? null : _providerType;
      final activeEmergency = _emergencyOnly ? true : null;

      List<ProviderModel> fetched;
      if (_patientLat != null && _patientLng != null) {
        fetched = await _providersRepository.getNearbyProviders(
          lat: _patientLat!,
          lng: _patientLng!,
          specialty: activeSpec,
          city: activeCity,
          providerType: activeType,
          isEmergency: activeEmergency,
          radiusKm: 15.0,
          limit: 50,
          includeLiveMap: true,
        );
      } else {
        fetched = await _providersRepository.listProviders(
          specialty: activeSpec,
          city: activeCity,
          providerType: activeType,
          isEmergency: activeEmergency,
          search: _searchQuery.trim().isNotEmpty ? _searchQuery.trim() : null,
          limit: 250,
        );
      }

      if (_searchQuery.trim().isNotEmpty) {
        final q = _searchQuery.trim().toLowerCase();
        fetched = fetched
            .where(
              (p) =>
                  p.facilityName.toLowerCase().contains(q) ||
                  p.doctorName.toLowerCase().contains(q) ||
                  p.specialty.toLowerCase().contains(q) ||
                  p.address.toLowerCase().contains(q) ||
                  p.city.toLowerCase().contains(q),
            )
            .toList();
      }

      final sorted = List<ProviderModel>.of(fetched)
        ..sort(ProviderModel.compareByVerifiedPriority);

      _providers = List<ProviderModel>.unmodifiable(sorted);
      _hasLoadedOnce = true;
    } catch (error) {
      _errorMessage = ApiClient.formatError(error, isArabic: isArabic);
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> selectSpecialty(String specialty, {bool isArabic = true}) async {
    _selectedSpecialty = specialty.isEmpty ? 'All' : specialty;
    await loadProviders(isArabic: isArabic);
  }

  Future<void> selectCityPreset(
    QuickCityPreset? preset, {
    bool isArabic = true,
  }) async {
    if (preset == null) {
      _selectedCity = 'all';
      _patientLat = null;
      _patientLng = null;
    } else {
      _selectedCity = preset.key;
      _patientLat = preset.lat;
      _patientLng = preset.lng;
    }
    await loadProviders(isArabic: isArabic);
  }

  Future<void> setProviderType(String type, {bool isArabic = true}) async {
    _providerType = type;
    await loadProviders(isArabic: isArabic);
  }

  Future<void> toggleEmergencyOnly({bool isArabic = true}) async {
    _emergencyOnly = !_emergencyOnly;
    await loadProviders(isArabic: isArabic);
  }

  Future<void> updateSearchQuery(String query, {bool isArabic = true}) async {
    _searchQuery = query;
    await loadProviders(isArabic: isArabic);
  }

  Future<void> detectGpsLocation({bool isArabic = true}) async {
    _gpsLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        throw Exception(
          isArabic
              ? 'يرجى تفعيل خدمة الموقع (GPS) على جهازك أو اختيار مدينة من القائمة.'
              : 'Location services are disabled. Pick a city preset below instead.',
        );
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        throw Exception(
          isArabic
              ? 'تم رفض إذن الموقع — يمكنك اختيار مدينتك يدوياً لعرض أقرب الأطباء.'
              : 'Location permission denied — select a city preset to browse providers.',
        );
      }

      final position = await Geolocator.getCurrentPosition();
      _patientLat = position.latitude;
      _patientLng = position.longitude;
      _selectedCity = 'all';
      _gpsLoading = false;
      notifyListeners();

      await loadProviders(isArabic: isArabic);
    } catch (error) {
      _gpsLoading = false;
      _errorMessage = error is Exception
          ? error.toString().replaceFirst('Exception: ', '')
          : ApiClient.formatError(error, isArabic: isArabic);
      notifyListeners();
    }
  }
}
