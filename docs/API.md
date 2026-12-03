# Medical Guide — REST API Reference Documentation

**Base URL:** `http://localhost:8000/api/v1`  
**Interactive Swagger UI:** `http://localhost:8000/docs`  
**OpenAPI Specification:** `http://localhost:8000/openapi.json`  
**Version:** 1.0.0

---

## 1. Authentication & Security Overview

- **Authentication Scheme:** Bearer Token (JSON Web Token — `JWT`)
- **Header Format:** `Authorization: Bearer <access_token>`
- **Token Validity:** 7 Days (10,080 minutes)
- **Password Security:** PBKDF2-HMAC-SHA256 (100,000 iterations, 16-byte random salt)
- **Role-Based Access Control (RBAC):**
  - `patient`: Can create assessments, answer follow-ups, submit cases for doctor review, and view personal history.
  - `doctor`: Can view the physician review queue, access clinical assessment details, and submit formal doctor reviews.

---

## 2. API Endpoints Directory

### 2.1 System Health

#### `GET /api/v1/health`
Checks backend service availability, database connectivity, and active ML model modules.

**Response `200 OK`:**
```json
{
  "status": "healthy",
  "service": "Medical Guide API",
  "version": "1.0.0",
  "location": "Tanta, Al-Gharbia, Egypt",
  "database": "SQLite (Connected)",
  "features": [
    "Calibrated ML Disease Classifier (T=0.545)",
    "Multi-Tier Urgency Engine (100% Emergency Recall)",
    "Haversine GPS Geolocation Provider Discovery",
    "Doctor Review Portal & Role-Based Access Control"
  ]
}
```

---

### 2.2 Authentication & Demo Accounts

#### `POST /api/v1/auth/register`
Registers a new user account as either a patient or physician.

**Request Body:**
```json
{
  "full_name": "عمر أحمد",
  "email": "omar@example.com",
  "password": "Password123",
  "role": "patient",
  "specialty": null
}
```

**Response `201 Created`:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 3,
    "full_name": "عمر أحمد",
    "email": "omar@example.com",
    "role": "patient",
    "specialty": null,
    "is_demo": false,
    "created_at": "2026-10-28T21:50:00Z"
  }
}
```

#### `POST /api/v1/auth/login`
Authenticates existing credentials and returns a signed JWT.

**Request Body:**
```json
{
  "email": "demo_patient@medicalguide.tanta.edu.eg",
  "password": "demo123456"
}
```

**Response `200 OK`:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "full_name": "مريض تجريبي (Demo Patient)",
    "email": "demo_patient@medicalguide.tanta.edu.eg",
    "role": "patient",
    "specialty": null,
    "is_demo": true,
    "created_at": "2026-10-28T21:40:00Z"
  }
}
```

#### `POST /api/v1/auth/demo/{role}`
One-click instant authentication bypass for presentation and evaluation (`role`: `patient` or `doctor`).

**Response `200 OK`:** Returns signed JWT for the requested role.

#### `GET /api/v1/auth/me`
Fetches authenticated user identity and permissions. Requires `Authorization: Bearer <token>`.

---

### 2.3 Clinical Decision Support (Assessments)

#### `POST /api/v1/assessments`
Submits a patient complaint. Performs:
1. Self-Harm & Suicide crisis interception.
2. Pediatric condition escalation (+1 tier for infants with fever/breathing distress).
3. Directional synonym expansion (e.g. `knee_pain` -> `joint_pain`).
4. Concept counting gate ($< 3$ distinct concepts triggers discriminative follow-up questions).
5. Calibrated disease prediction (Temperature $T=0.545$, discrete confidence High/Medium/Low).
6. Multi-tier urgency calculation (Tiers A/B/C/D).
7. Nearest healthcare provider discovery based on patient GPS coordinates.

**Request Body:**
```json
{
  "text": "وجع شديد في فم المعدة وحموضة وحرقان مستمر بعد الاكل وترجيع",
  "confirmed_symptoms": [],
  "denied_symptoms": [],
  "patient_lat": 30.7950,
  "patient_lng": 31.0000
}
```

**Response `201 Created`:**
```json
{
  "id": 1,
  "patient_id": 1,
  "raw_text": "وجع شديد في فم المعدة وحموضة وحرقان مستمر بعد الاكل وترجيع",
  "extracted_symptoms": ["abdominal_pain", "acidity", "vomiting"],
  "confirmed_symptoms": [],
  "denied_symptoms": [],
  "concept_count": 3,
  "is_pediatric": false,
  "status": "success",
  "top1_disease": "GERD",
  "top1_canonical": "GERD (Gastroesophageal Reflux Disease)",
  "top1_name_ar": "ارتجاع المريء المعدي",
  "top3_diseases": [
    {
      "disease": "GERD",
      "canonical_name": "GERD (Gastroesophageal Reflux Disease)",
      "name_ar": "ارتجاع المريء المعدي",
      "specialty": "Gastroenterology",
      "urgency": "Normal"
    },
    {
      "disease": "Typhoid",
      "canonical_name": "Typhoid Fever",
      "name_ar": "حمى التيفود",
      "specialty": "Internal Medicine",
      "urgency": "Important"
    },
    {
      "disease": "Peptic ulcer diseae",
      "canonical_name": "Peptic Ulcer Disease",
      "name_ar": "قرحة المعدة والاثني عشر",
      "specialty": "Gastroenterology",
      "urgency": "Important"
    }
  ],
  "confidence_level": "High",
  "specialty": "Gastroenterology",
  "specialty_display": "Gastroenterology",
  "urgency": "Important",
  "is_emergency": false,
  "emergency_instructions": null,
  "description": "Gastroesophageal reflux disease, or GERD, is a digestive disorder...",
  "precautions": [
    "avoid fatty spicy food",
    "avoid lying down after eating",
    "maintain healthy weight",
    "exercise"
  ],
  "follow_up_questions": [],
  "patient_lat": 30.795,
  "patient_lng": 31.0,
  "submitted_for_review": false,
  "created_at": "2026-10-28T21:55:00Z",
  "updated_at": "2026-10-28T21:55:00Z",
  "reviews": [],
  "recommended_providers": [
    {
      "id": 14,
      "doctor_name": "وحدة الجهاز الهضمي والكبد ومناظير القنوات المرارية - مستشفى الباطنة الجامعي",
      "specialty": "Gastroenterology",
      "facility_name": "مستشفى الباطنة التخصصي جامعة طنطا",
      "facility_type": "Hospital",
      "city": "Tanta",
      "governorate": "Gharbia",
      "address": "شارع الجيش، طنطا",
      "phone": "0403337544",
      "rating": 4.8,
      "source_url": "https://medicine.tanta.edu.eg",
      "notes": "مناظير المعدة والقولون المتقدمة...",
      "latitude": 30.8012,
      "longitude": 30.9958,
      "google_maps_url": "https://www.google.com/maps/search/?api=1&query=30.8012,30.9958",
      "is_emergency": false,
      "is_sample": false,
      "distance_km": 0.8,
      "estimated_drive_minutes": 4,
      "google_maps_directions_url": "https://www.google.com/maps/dir/?api=1&destination=30.8012,30.9958&origin=30.795,31.0",
      "source": "verified_db"
    }
  ]
}
```

#### `POST /api/v1/assessments/{id}/followup`
Answers follow-up questions from interactive gating. Excludes denied symptoms so they never re-appear.

**Request Body:**
```json
{
  "confirmed_symptoms": ["stiff_neck"],
  "denied_symptoms": ["vomiting"],
  "patient_lat": 30.7950,
  "patient_lng": 31.0000
}
```

#### `POST /api/v1/assessments/{id}/submit-review`
Patient submits the assessment to the Physician Triage Queue for clinical doctor review.

#### `GET /api/v1/assessments`
Lists assessment history. Authenticated patients view their own cases; physicians view the full triage queue.

#### `GET /api/v1/assessments/{id}`
Fetches full details of a specific clinical assessment, including attached physician reviews.

---

### 2.4 Healthcare Providers Directory & Geolocation

#### `GET /api/v1/providers`
Lists and filters verified healthcare providers across Egypt.

**Query Parameters:**
- `specialty` *(string, optional)*: Filter by clinical specialty (e.g. `Cardiology`, `Pediatrics`).
- `city` *(string, optional)*: Filter by city (e.g. `Tanta`, `Cairo`, `Alexandria`).
- `governorate` *(string, optional)*: Filter by governorate (e.g. `Gharbia`, `Cairo`).
- `is_emergency` *(bool, optional)*: Filter facilities with 24/7 Emergency Departments.
- `search` *(string, optional)*: Keyword search matching name, facility, or address.
- `skip` *(int, default=0)*, `limit` *(int, default=50)*.

#### `GET /api/v1/providers/nearby`
Calculates exact Haversine distance from the patient's coordinates to all facilities in Egypt and returns closest matches sorted ascending by distance.

**Query Parameters:**
- `lat` *(float, required)*: Patient GPS Latitude (e.g. `30.7950` for Tanta).
- `lng` *(float, required)*: Patient GPS Longitude (e.g. `31.0000` for Tanta).
- `specialty` *(string, optional)*: Filter by specialty.
- `is_emergency` *(bool, optional)*: Filter emergency departments.
- `radius_km` *(float, default=50.0)*: Search radius in kilometers.
- `limit` *(int, default=10)*: Maximum facilities to return.
- `include_live_map` *(bool, default=false)*: Enables live Google Places or OSM Overpass augmentation.

**Response Example:**
```json
[
  {
    "id": 1,
    "doctor_name": "مستشفى الطوارئ الجامعي بطنطا",
    "specialty": "Emergency Medicine",
    "facility_name": "مستشفى الطوارئ الجامعي بطنطا",
    "facility_type": "Hospital",
    "city": "Tanta",
    "governorate": "Gharbia",
    "address": "شارع الجيش، المجمع الطبي لكليات جامعة طنطا",
    "phone": "0403357002",
    "rating": 4.8,
    "latitude": 30.8005,
    "longitude": 30.9961,
    "google_maps_url": "https://www.google.com/maps/search/?api=1&query=30.8005,30.9961",
    "is_emergency": true,
    "is_sample": false,
    "distance_km": 0.72,
    "estimated_drive_minutes": 4,
    "google_maps_directions_url": "https://www.google.com/maps/dir/?api=1&destination=30.8005,30.9961&origin=30.795,31.0",
    "source": "verified_db"
  }
]
```

---

### 2.5 Doctor Review Portal

#### `GET /api/v1/doctor/stats`
*(Requires `doctor` role)* Returns aggregate clinical triage metrics.

**Response Example:**
```json
{
  "total_submitted_cases": 3,
  "pending_review_cases": 2,
  "completed_reviews": 1,
  "emergency_cases_count": 2,
  "specialty_distribution": {
    "Gastroenterology": 1,
    "Emergency Medicine": 2
  },
  "urgency_breakdown": {
    "Important": 1,
    "Emergency": 2
  }
}
```

#### `GET /api/v1/doctor/cases`
*(Requires `doctor` role)* Lists patient cases submitted for review. Supports `specialty` and `urgency` query filters.

#### `GET /api/v1/doctor/cases/{id}`
*(Requires `doctor` role)* Retrieves full case payload for clinical examination.

#### `POST /api/v1/doctor/cases/{id}/review`
*(Requires `doctor` role)* Submits verified physician diagnosis, clinical recommendations, and optional AI override.

**Request Body:**
```json
{
  "doctor_diagnosis_notes": "أعراض نموذجية لارتجاع المريء والتهاب جدار المعدة الحاد.",
  "clinical_recommendations": "يرجى الالتزام بمضادات الحموضة وإجراء تحليل جرثومة المعدة H. Pylori.",
  "urgency_override": "Important",
  "recommended_specialty_override": "Gastroenterology",
  "agreed_with_ai": true
}
```

---

## 3. Python Client Example

```python
import requests

BASE_URL = "http://localhost:8000/api/v1"

# 1. Login as Demo Patient
auth_resp = requests.post(f"{BASE_URL}/auth/demo/patient")
token = auth_resp.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 2. Run Assessment with Patient GPS Coordinates
payload = {
    "text": "الم شديد وضغط في صدري مع عرق بارد وتنميل في دراعي الشمال",
    "patient_lat": 30.7950,
    "patient_lng": 31.0000
}
assess_resp = requests.post(f"{BASE_URL}/assessments", json=payload, headers=headers)
case = assess_resp.json()

print(f"Status: {case['status']}")
print(f"Urgency: {case['urgency']}")
print(f"Top 1: {case['top1_disease']}")
print(f"Nearest ER Facility: {case['recommended_providers'][0]['facility_name']} ({case['recommended_providers'][0]['distance_km']} km)")
print(f"Directions URL: {case['recommended_providers'][0]['google_maps_directions_url']}")
```
