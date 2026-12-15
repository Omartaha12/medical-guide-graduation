import 'package:flutter/foundation.dart' show immutable;

@immutable
class ProviderModel {
  const ProviderModel({
    required this.id,
    required this.doctorName,
    required this.specialty,
    required this.facilityName,
    required this.address,
    required this.phone,
    required this.latitude,
    required this.longitude,
    this.doctorTitle = 'استشاري',
    this.facilityType = 'Hospital',
    this.providerType = 'hospital',
    this.city = 'Tanta',
    this.governorate = 'Gharbia',
    this.rating = 4.8,
    this.fees,
    this.subSpecialtyTags,
    this.reviewsHighlights,
    this.availabilityTimeframe,
    this.distanceKm,
    this.estimatedDriveMinutes,
    this.googleMapsUrl,
    this.googleMapsDirectionsUrl,
    this.isEmergency = false,
    this.isSample = false,
    this.source = 'local_verified_tanta',
  });

  final int id;
  final String doctorName;
  final String? doctorTitle;
  final String specialty;
  final String facilityName;
  final String facilityType;
  final String providerType;
  final String city;
  final String governorate;
  final String address;
  final String phone;
  final double rating;
  final int? fees;
  final String? subSpecialtyTags;
  final String? reviewsHighlights;
  final String? availabilityTimeframe;
  final double? distanceKm;
  final int? estimatedDriveMinutes;
  final double latitude;
  final double longitude;
  final String? googleMapsUrl;
  final String? googleMapsDirectionsUrl;
  final bool isEmergency;
  final bool isSample;
  final String? source;

  String get bestMapsUrl {
    final directions = (googleMapsDirectionsUrl ?? '').trim();
    if (directions.isNotEmpty) return directions;
    final direct = (googleMapsUrl ?? '').trim();
    if (direct.isNotEmpty) return direct;
    return 'https://www.google.com/maps/search/?api=1&query=$latitude,$longitude';
  }

  List<String> get tagList {
    final raw = (subSpecialtyTags ?? '').trim();
    if (raw.isEmpty) return const <String>[];
    return raw
        .split(RegExp(r'[،,]'))
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .take(3)
        .toList(growable: false);
  }

  static int compareByVerifiedPriority(ProviderModel a, ProviderModel b) {
    if (a.isSample != b.isSample) {
      return a.isSample ? 1 : -1;
    }
    final distA = a.distanceKm;
    final distB = b.distanceKm;
    if (distA != null && distB != null && distA != distB) {
      return distA.compareTo(distB);
    }
    if (distA != null && distB == null) return -1;
    if (distA == null && distB != null) return 1;
    return b.rating.compareTo(a.rating);
  }

  factory ProviderModel.fromJson(Map<String, dynamic> json) {
    return ProviderModel(
      id: (json['id'] as num?)?.toInt() ?? 0,
      doctorName: json['doctor_name'] as String? ?? '',
      doctorTitle: json['doctor_title'] as String?,
      specialty: json['specialty'] as String? ?? 'Internal Medicine',
      facilityName: json['facility_name'] as String? ?? '',
      facilityType: json['facility_type'] as String? ?? 'Hospital',
      providerType: json['provider_type'] as String? ?? 'hospital',
      city: json['city'] as String? ?? 'Tanta',
      governorate: json['governorate'] as String? ?? 'Gharbia',
      address: json['address'] as String? ?? '',
      phone: json['phone'] as String? ?? '',
      rating: (json['rating'] as num?)?.toDouble() ?? 4.8,
      fees: (json['fees'] as num?)?.toInt(),
      subSpecialtyTags: json['sub_specialty_tags'] as String?,
      reviewsHighlights: json['reviews_highlights'] as String?,
      availabilityTimeframe: json['availability_timeframe'] as String?,
      distanceKm: (json['distance_km'] as num?)?.toDouble(),
      estimatedDriveMinutes:
          (json['estimated_drive_minutes'] as num?)?.toInt(),
      latitude: (json['latitude'] as num?)?.toDouble() ?? 30.7965,
      longitude: (json['longitude'] as num?)?.toDouble() ?? 31.0004,
      googleMapsUrl: json['google_maps_url'] as String?,
      googleMapsDirectionsUrl: json['google_maps_directions_url'] as String?,
      isEmergency: json['is_emergency'] as bool? ?? false,
      isSample: json['is_sample'] as bool? ?? false,
      source: json['source'] as String?,
    );
  }
}
