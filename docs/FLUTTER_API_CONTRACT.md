# Flutter Mobile Integration & API Contract — Medical Guide (`دليل طبي`)

This specification documents all REST endpoints, headers, multipart/JSON payloads, Pydantic v2 response models, Base64 Grad-CAM rendering, and ready-to-use Dart `dio` model classes for connecting a **Flutter mobile application** (`Android` / `iOS`) directly to the FastAPI backend.

---

## 1. Base URL, CORS & Authentication Headers

| Environment | Base API URL | Notes |
|---|---|---|
| **Android Emulator** | `http://10.0.2.2:8000/api/v1` | Routes directly to host `127.0.0.1:8000` |
| **iOS Simulator / macOS** | `http://127.0.0.1:8000/api/v1` | Loopback to local FastAPI |
| **Physical Device (LAN)** | `http://<HOST_LAN_IP>:8000/api/v1` | Start uvicorn with `--host 0.0.0.0 --port 8000` |

- **CORS Policy:** Configured via `CORSMiddleware` (`allow_origins=["*"]`, `allow_methods=["*"]`, `allow_headers=["*"]`).
- **Standard Auth Headers:**
  ```http
  Authorization: Bearer <access_token>
  Accept-Language: ar   # or "en"
  ```
- **Privacy Guarantee:** Image endpoints process bytes strictly in-memory (`io.BytesIO`); zero temporary or patient images touch server disk (`stored_path="memory://in-memory"`).

---

## 2. Core Endpoint Reference

### A. Authentication (`POST /auth/demo/patient`, `POST /auth/login`, `POST /auth/register`)
- **Demo Patient Instant Token:** `POST /api/v1/auth/demo/patient` (no body) -> returns `Token`:
  ```json
  {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "user": { "id": 1, "full_name": "...", "email": "...", "role": "patient", "is_demo": true }
  }
  ```

### B. Multi-Modality Radiology (`POST /images/radiology/analyze` & `POST /images/analyze`)
- **Content-Type:** `multipart/form-data` (field name: `file`, extensions: `.jpg .jpeg .png .webp .bmp .tiff`, max `10 MB`, `Authorization: Bearer <token>`).
- **`POST /api/v1/images/radiology/analyze` Response (`RadiologyResult`):**
  ```json
  {
    "modality": "chest_xray",
    "status": "screened_chest_xray",
    "confidence": 0.7812,
    "findings": [
      {
        "pathology": "Lung Opacity",
        "label_en": "Pulmonary Opacity Indicator",
        "label_ar": "عتامة رئوية استرشادية",
        "score": 0.7812,
        "confidence_level": "High",
        "confidence_level_ar": "مرتفع",
        "positive_indicator": true
      }
    ],
    "gradcam_base64": "data:image/png;base64,iVBORw0KGgo...",
    "gradcam_target": "Lung Opacity",
    "recommended_specialty": "Pulmonology",
    "home_care_tips": ["Avoid smoking...", "Keep hydrated..."],
    "home_care_tips_ar": ["تجنب التدخين...", "الحفاظ على الراحة..."],
    "disclaimer": "Clinical Disclaimer: Automated screening aids only...",
    "disclaimer_ar": "تنبيه طبي: نتائج تحليل الأشعة...",
    "specialist_model": "torchxrayvision (densenet121-res224-all)",
    "inference_time_ms": 182.4,
    "summary_ar": "...",
    "summary_en": "...",
    "urgency_hint": "Important",
    "stage1_router": { "decision": "chest_xray", "confidence": 0.92 }
  }
  ```
- **Supported `modality` Values:** `"chest_xray"`, `"brain_mri"`, `"bone_xray"`, `"unsupported"` (returns `status="not_available"`, `gradcam_base64=null`).
- **Unified Document & Scan Endpoint (`POST /api/v1/images/analyze`):** Auto-routes `Prescription`, `Lab_Report`, `Medical_Scan`, or `Skin_Lesion`. For `Medical_Scan`, returns `ImageUploadResponse` containing both `stage2_result` and typed `radiology_result`.

### C. Prescription & Lab Report OCR (`POST /api/v1/images/analyze`)
- Accepts `multipart/form-data` (`file`) and returns:
  - `modality`: `"Prescription"` or `"Lab_Report"`
  - `extracted_text`: Raw OCR lines (`GeminiOCRExtractor` primary + `RapidOCR` offline fallback)
  - `stage2_result`:
    - Prescription -> `detected_medications` (`drug`, `dosage`, `matched_pharmacy_product`, `active_ingredient`, `source`), `suggested_specialty`
    - Lab Report -> `analytes` (`analyte_key`, `label`, `numeric_value`, `unit`, `reference_range`, `status` = `HIGH` | `LOW` | `NORMAL`), `abnormal_findings_count`

### D. Clinical Symptom Triage (`POST /api/v1/assessments`, `POST /api/v1/assessments/{id}/followup`)
- **JSON Request (`AssessmentCreate`):**
  ```json
  {
    "text": "وجع شديد في فم المعدة وحموضة وحرقان بعد الأكل",
    "confirmed_symptoms": [],
    "denied_symptoms": [],
    "patient_lat": 30.7965,
    "patient_lng": 31.0004,
    "patient_context": { "age_group": "adult", "sex": "male", "duration": "acute", "severity": 6 }
  }
  ```
- **Response (`AssessmentOut`):** Returns `status` (`"success" | "more_symptoms_needed" | "emergency_alert" | "safety_alert"`), `top1_disease_en` / `top1_disease_ar`, `top3_diseases`, `confidence_level`, `specialty`, `urgency`, `is_emergency`, `precautions_en` / `precautions_ar`, `home_care_tips_en` / `home_care_tips_ar` (always `[]` when `is_emergency == true`), `watch_out_signs_en` / `watch_out_signs_ar`, `follow_up_questions`, and `recommended_providers`.

### E. Geo-Spatial Healthcare Providers (`GET /api/v1/providers` & `GET /api/v1/providers/nearby`)
- **Query Params:** `?lat=30.4648&lng=31.1832&specialty=Cardiology&include_live_map=true&radius_km=8&limit=10`
- **Routing:** Automatically serves closest Delta specialists with fees & highlights in `Tanta`, `Shebin El-Kom`, `Menouf`, `Banha`, `El-Mahalla El-Kubra`, and `Berket El-Sabaa` (`source="tabibak_delta_directory"` / `"local_verified_tanta"`), and queries OpenStreetMap Overpass live (`source="live_osm"`) elsewhere in Egypt.
- **Provider Fields (`HealthcareProviderOut`):** `id`, `doctor_name`, `doctor_title`, `specialty`, `facility_name`, `provider_type`, `city`, `address`, `phone`, `fees` (`int?`), `sub_specialty_tags` (`String?`), `reviews_highlights` (`String?`), `rating`, `distance_km`, `estimated_drive_minutes`, `google_maps_directions_url`, `is_emergency`, `is_sample`, `source`.

---

## 3. Flutter `dio` Client & Dart Model Mapping

```dart
import 'dart:convert';
import 'dart:typed_data';
import 'package:dio/dio.dart';

class RadiologyFindingModel {
  final String pathology;
  final String labelEn;
  final String labelAr;
  final double score;
  final String confidenceLevel;
  final String confidenceLevelAr;
  final bool positiveIndicator;

  RadiologyFindingModel({
    required this.pathology,
    required this.labelEn,
    required this.labelAr,
    required this.score,
    required this.confidenceLevel,
    required this.confidenceLevelAr,
    required this.positiveIndicator,
  });

  factory RadiologyFindingModel.fromJson(Map<String, dynamic> json) => RadiologyFindingModel(
        pathology: json['pathology'] ?? '',
        labelEn: json['label_en'] ?? '',
        labelAr: json['label_ar'] ?? '',
        score: (json['score'] as num?)?.toDouble() ?? 0.0,
        confidenceLevel: json['confidence_level'] ?? 'Low',
        confidenceLevelAr: json['confidence_level_ar'] ?? 'منخفض',
        positiveIndicator: json['positive_indicator'] ?? false,
      );
}

class RadiologyResultModel {
  final String modality;
  final String status;
  final double confidence;
  final List<RadiologyFindingModel> findings;
  final String? gradcamBase64;
  final String recommendedSpecialty;
  final List<String> homeCareTips;
  final List<String> homeCareTipsAr;
  final String disclaimer;
  final String disclaimerAr;

  RadiologyResultModel({
    required this.modality,
    required this.status,
    required this.confidence,
    required this.findings,
    this.gradcamBase64,
    required this.recommendedSpecialty,
    required this.homeCareTips,
    required this.homeCareTipsAr,
    required this.disclaimer,
    required this.disclaimerAr,
  });

  factory RadiologyResultModel.fromJson(Map<String, dynamic> json) => RadiologyResultModel(
        modality: json['modality'] ?? 'unsupported',
        status: json['status'] ?? 'not_available',
        confidence: (json['confidence'] as num?)?.toDouble() ?? 0.0,
        findings: (json['findings'] as List<dynamic>? ?? [])
            .map((e) => RadiologyFindingModel.fromJson(e as Map<String, dynamic>))
            .toList(),
        gradcamBase64: json['gradcam_base64'] as String?,
        recommendedSpecialty: json['recommended_specialty'] ?? 'Internal Medicine',
        homeCareTips: List<String>.from(json['home_care_tips'] ?? []),
        homeCareTipsAr: List<String>.from(json['home_care_tips_ar'] ?? []),
        disclaimer: json['disclaimer'] ?? '',
        disclaimerAr: json['disclaimer_ar'] ?? '',
      );

  /// Converts "data:image/png;base64,..." directly to bytes for Flutter Image.memory()
  Uint8List? decodeGradcamBytes() {
    if (gradcamBase64 == null || gradcamBase64!.isEmpty) return null;
    final clean = gradcamBase64!.contains(',')
        ? gradcamBase64!.split(',').last
        : gradcamBase64!;
    return base64Decode(clean);
  }
}

Future<RadiologyResultModel> uploadScanWithDio(Dio dio, String filePath, String jwt) async {
  final formData = FormData.fromMap({
    'file': await MultipartFile.fromFile(filePath, filename: 'scan.png'),
  });
  final res = await dio.post(
    'http://10.0.2.2:8000/api/v1/images/radiology/analyze',
    data: formData,
    options: Options(headers: {'Authorization': 'Bearer $jwt', 'Accept-Language': 'ar'}),
  );
  return RadiologyResultModel.fromJson(res.data as Map<String, dynamic>);
}
```
