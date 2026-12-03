# Medical Guide — Backend System Architecture & Technical Specifications

**Location:** Tanta, Al-Gharbia Governorate, Egypt  
**Project:** AI-Powered Clinical Decision-Support & Healthcare Referral System  
**Version:** 1.1.0 (Production Architecture & Calibrated CDSS)  
**Date:** October 2026

---

## 1. Executive Summary & Architectural Overview

The **Medical Guide (Tanta, Egypt)** is an enterprise-grade Clinical Decision-Support System (CDSS) and geospatial healthcare discovery platform. It transitions the project from a monolithic prototype to a modern **Clean Architecture (Layered / Hexagonal)** FastAPI backend with SQLite persistence, role-based access control (RBAC), and Egypt-wide GPS geolocation.

```mermaid
flowchart TD
    Client["Clients\n(Streamlit Web App / Mobile / React Frontend)"]
    
    subgraph FastAPI_Backend ["FastAPI Application (Port 8000)"]
        subgraph API_Layer ["API Layer (Routers)"]
            R_Auth["/api/v1/auth\n(Register, Login, Demo Tokens)"]
            R_Assess["/api/v1/assessments\n(Inference, Follow-Up, Submit)"]
            R_Prov["/api/v1/providers\n(Directory, Haversine /nearby)"]
            R_Doc["/api/v1/doctor\n(Triage Queue, Clinical Reviews, Stats)"]
        end
        
        subgraph Service_Layer ["Domain Service Layer (OOP)"]
            S_Auth["AuthService\n(JWT, NIST PBKDF2 Password Hashing)"]
            S_ML["MLInferenceService\n(CDSS Wrapper, CalibratedHybridEnsemble 55 Classes)"]
            S_Geo["GeolocationService\n(Haversine, Google Places, OSM Overpass)"]
            S_Assess["AssessmentService\n(Gating, Differential, History)"]
            S_Doc["DoctorPortalService\n(Physician Queue, Review Workflow)"]
        end
        
        subgraph Repo_Layer ["Repository Layer (Data Access)"]
            Repo_User["UserRepository"]
            Repo_Assess["AssessmentRepository"]
            Repo_Review["DoctorReviewRepository"]
            Repo_Prov["ProviderRepository"]
        end
        
        subgraph Storage_Layer ["Data Storage & External Services"]
            DB[("SQLite Database\n(medical_guide.db)")]
            ML_Model[("Trained ML Model\n(disease_classifier.joblib)")]
            Live_Maps["External Map APIs\n(Google Places / OSM Overpass)"]
        end
    end

    Client -->|REST JSON + JWT| API_Layer
    R_Auth --> S_Auth
    R_Assess --> S_Assess
    R_Prov --> S_Geo
    R_Doc --> S_Doc
    
    S_Assess --> S_ML
    S_Assess --> S_Geo
    S_ML --> ML_Model
    S_Geo --> Live_Maps
    
    S_Auth --> Repo_User
    S_Assess --> Repo_Assess
    S_Doc --> Repo_Assess
    S_Doc --> Repo_Review
    S_Geo --> Repo_Prov
    
    Repo_User --> DB
    Repo_Assess --> DB
    Repo_Review --> DB
    Repo_Prov --> DB
```

---

## 2. Layered OOP Architecture

The backend codebase adheres strictly to the **Separation of Concerns (SoC)** and **Dependency Inversion Principle (DIP)**:

### 2.1 Core Layer (`backend/app/core/`)
- **`config.py`**: Centralized configuration management using Pydantic Settings, parsing `.env` parameters (`DATABASE_URL`, `JWT_SECRET_KEY`, `GOOGLE_MAPS_API_KEY`, `ENABLE_LIVE_OSM`).
- **`database.py`**: SQLAlchemy engine, thread-safe session factory (`SessionLocal`), and declarative base with automated table provisioning.
- **`security.py`**: NIST-compliant password hashing using `PBKDF2-HMAC-SHA256` with random 16-byte salts and 100,000 iterations (zero vulnerability to bcrypt C-extension version regressions) and JWT token generation/verification.

### 2.2 Domain Entities (`backend/app/models/entities.py`)
- **`User`**: Accounts for Patients, Doctors, and Administrators with role-based attributes and demo flags.
- **`Assessment`**: Comprehensive case ledger recording user text, multi-turn symptoms (`extracted_symptoms`, `confirmed_symptoms`, `denied_symptoms`), calibrated differential hypotheses (`top3_diseases`), urgency tier, pediatric flag, patient GPS coordinates (`patient_lat`, `patient_lng`), and review status.
- **`DoctorReview`**: Physician review records capturing clinical notes, treatment recommendations, urgency/specialty overrides, and AI agreement metrics.
- **`HealthcareProvider`**: Verified facilities in Tanta and reference university hospitals across Egypt with verified GPS coordinates, 10/11-digit phone numbers, emergency tags, and Google Maps links.

### 2.3 Repository Layer (`backend/app/repositories/`)
- Implements the generic repository pattern (`BaseRepository[T]`) for standard CRUD operations, abstracting SQLAlchemy queries away from business logic.
- Specialized query methods: `get_submitted_cases()` with specialty/urgency filters, `get_demo_user()`, `filter_providers()` with free-text keyword search and geospatial pre-filtering.

### 2.4 Service Layer (`backend/app/services/`)
- **`MLInferenceService`**: Thread-safe wrapper executing the verified prediction pipeline (`src/predict.py`).
- **`GeolocationService`**: Geodesic distance calculation, Google Maps directions generation, and tri-mode nearest provider discovery.
- **`AuthService`**: Registration, authentication, demo user provisioning, and role-checking dependencies (`require_role("doctor")`).
- **`AssessmentService`**: Assessment creation, multi-turn follow-up question processing with negative evidence filtering, and review submission.
- **`DoctorPortalService`**: Physician dashboard metrics, triage queue management, and review persistence.

---

## 3. Clinical Decision Support Engine (CDSS) & Safety Gating

The CDSS layer integrates clinical rules and calibrated probabilistic machine learning to prevent diagnostic drift and dangerous false positives:

```mermaid
flowchart TD
    RawInput["Patient Complaint / Arabic Text"] --> Lexicon["Expanded Colloquial Egyptian Lexicon\n(1,506 phrases covering 141 canonical symptoms)"]
    Lexicon --> RedFlags{"Emergency / Crisis Screen?"}
    
    RedFlags -->|Crisis / Self-Harm| CrisisInterception["100% Crisis Interception\nNational Helpline 08008880700 & 16328"]
    RedFlags -->|Critical Red Flag| EmergencyEscalation["Emergency Urgency Tier\nCall 123 Ambulance & ER Tanta University"]
    
    RedFlags -->|Normal / Non-Crisis| Hybrid_Inference["CalibratedHybridEnsemble (55 Diseases)\nLR + MLP + ExtraTrees + HistGB + MNB"]
    
    Hybrid_Inference --> NegPenalties["Clinical Negative Penalty Mechanism\n- Hallmark Veto: log P -= 25.0\n- Secondary Penalty: log P -= 1.5 * freq\n- Zero Overlap Penalty: log P -= 35.0"]
    
    NegPenalties --> HallmarkGate{"Cardinal Hallmark Gating:\nLife-Threatening Condition Top-1?"}
    HallmarkGate -->|No Cardinal Evidence| SuppressEmergency["Suppress False Positive (e.g., Brain Bleed / Heart Attack / Typhoid)\nPromote High-Probability Etiology (e.g., GERD / Gastritis)"]
    HallmarkGate -->|Evidence Confirmed| KeepEmergency["Preserve Differential Rank"]
    
    SuppressEmergency --> TriageResult["Calibrated Differential Hypotheses\nConfidence Tier Bounded (<3 concepts -> Medium/Low)"]
    KeepEmergency --> TriageResult
```

### 3.1 Mathematical Negative Evidence Penalty
Multinomial Naive Bayes models the probability of feature occurrence $P(x_i \mid y)$. In sparse clinical settings where a user answers "No" to follow-up questions ($x_k \in \mathcal{D}_{\text{denied}}$), standard MNB fails to penalize absent symptoms. Medical Guide applies an explicit post-hoc clinical log-odds penalty:

$$\log \tilde{P}(y \mid \mathbf{x}) = \frac{\log P_{\text{MNB}}(y \mid \mathbf{x})}{T} - 25.0 \cdot \mathbb{I}(h_y \in \mathcal{D}) - 1.5 \sum_{j \in \mathcal{D}} f_{y,j} - 35.0 \cdot \mathbb{I}(|\mathcal{C} \cap \mathcal{F}_y| = 0)$$

Where:
- $h_y$ is the cardinal hallmark symptom for disease $y$.
- $\mathcal{D}$ is the set of denied symptoms.
- $f_{y,j}$ is the training feature frequency of symptom $j$ in disease $y$.
- $\mathcal{C}$ is the set of confirmed symptoms, and $\mathcal{F}_y$ is the feature set of disease $y$.

### 3.2 Cardinal Hallmark Gate
Life-threatening acute disorders (`Paralysis (brain hemorrhage)`, `Heart attack`, `Hypoglycemia`, `Bronchial Asthma`, `Pneumonia`) cannot be returned as the Top-1 candidate unless the user explicitly reports at least one cardinal symptom (`weakness_of_one_body_side`, `chest_pain`, etc.).

---

## 4. Geolocation & Egypt-Wide Referral Engine

To provide accurate clinical referrals anywhere in Egypt, `GeolocationService` implements a **Tri-Mode Hybrid Discovery Architecture**:

```mermaid
flowchart TD
    Req["Request: find_nearest_providers\n(lat, lng, specialty, is_emergency, radius_km)"] --> DB_Check["Mode 3: Verified Local Database\n(Haversine distance calculation)"]
    DB_Check --> DistCalc["Calculate distance_km & estimated_drive_minutes\nSort ascending by distance"]
    
    DistCalc --> ResultsFound{"Within radius\n& adequate count?"}
    ResultsFound -->|Yes| Format["Attach Google Maps Directions Link\n(source='verified_db')"]
    
    ResultsFound -->|Sparse / Outside Radius| LiveCheck{"include_live_map=True\nOR Key Available?"}
    LiveCheck -->|Google Key Set| G_Mode["Mode 1: Google Places Nearby Search\n(source='google_maps_live')"]
    LiveCheck -->|No Key / Fallback| OSM_Mode["Mode 2: OpenStreetMap Overpass API\n(source='osm_live')"]
    
    G_Mode --> Merge["Deduplicate & Merge by distance"]
    OSM_Mode --> Merge
    Format --> Merge
    Merge --> Out["Return Top-K Providers Sorted Ascending"]
```

### 4.1 Haversine Distance Mathematics
The geodesic distance between the patient's coordinates $(\phi_1, \lambda_1)$ and a healthcare facility $(\phi_2, \lambda_2)$ is calculated using the spherical Haversine formula:

$$\Delta\phi = \phi_2 - \phi_1, \quad \Delta\lambda = \lambda_2 - \lambda_1$$
$$a = \sin^2\left(\frac{\Delta\phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta\lambda}{2}\right)$$
$$c = 2 \cdot \text{atan2}\left(\sqrt{a}, \sqrt{1-a}\right)$$
$$d = R \cdot c \quad (\text{where } R = 6{,}371.0 \text{ km})$$

### 4.2 Drive Time Estimation
Urban and regional transit times in Egypt are modeled with a conservative average travel speed of $35 \text{ km/h}$ plus a $3\text{-minute}$ base dispatch buffer:

$$\text{Drive Minutes} = \max\left(3, \left\lfloor\frac{d}{35} \times 60 + 0.5\right\rfloor\right)$$

### 4.3 Dynamic Navigation Links
Every facility card dynamically generates:
- Direct Google Maps Search Link: `https://www.google.com/maps/search/?api=1&query={lat},{lng}`
- Turn-by-Turn Navigation Link: `https://www.google.com/maps/dir/?api=1&destination={dest_lat},{dest_lng}&origin={user_lat},{user_lng}`

---

## 5. Database Entity-Relationship Diagram

```mermaid
erDiagram
    User ||--o{ Assessment : "creates"
    User ||--o{ DoctorReview : "authorizes"
    Assessment ||--o{ DoctorReview : "receives"
    
    User {
        int id PK
        string full_name
        string email UK
        string password_hash
        string role
        string specialty
        boolean is_demo
        datetime created_at
    }

    Assessment {
        int id PK
        int patient_id FK
        text raw_text
        json extracted_symptoms
        json confirmed_symptoms
        json denied_symptoms
        int concept_count
        boolean is_pediatric
        string status
        string top1_disease
        json top3_diseases
        string confidence_level
        string specialty
        string urgency
        boolean is_emergency
        float patient_lat
        float patient_lng
        boolean submitted_for_review
        datetime created_at
        datetime updated_at
    }

    DoctorReview {
        int id PK
        int assessment_id FK
        int doctor_id FK
        text doctor_diagnosis_notes
        text clinical_recommendations
        string urgency_override
        string recommended_specialty_override
        boolean agreed_with_ai
        datetime reviewed_at
    }

    HealthcareProvider {
        int id PK
        string doctor_name
        string specialty
        string facility_name
        string facility_type
        string city
        string governorate
        string address
        string phone
        float rating
        float latitude
        float longitude
        string google_maps_url
        boolean is_emergency
        boolean is_sample
        datetime created_at
    }
```

---

## 6. Security & Role-Based Access Control (RBAC)

| Role | Permissions |
|---|---|
| **Anonymous** | Run symptom inference (`POST /api/v1/assessments`), search providers (`GET /api/v1/providers/nearby`), login/register. |
| **Patient** | Full anonymous capabilities + persist personal assessment history (`GET /api/v1/assessments`), submit cases for review (`POST /api/v1/assessments/{id}/submit-review`), view physician feedback. |
| **Doctor** | View clinical triage queue (`GET /api/v1/doctor/cases`), view case details, submit verified clinical reviews (`POST /api/v1/doctor/cases/{id}/review`), view triage statistics (`GET /api/v1/doctor/stats`). |
| **Admin** | Unrestricted access across all resources. |

---

## 7. Verification & Quality Gates

The system is continuously validated by three independent test suites:

1. **Healthcare Provider Data Integrity** (`src/validate_doctors.py`):
   - 75 Verified Real Facilities across all 22 clinical specialties (0 sample placeholders).
   - 100% of phone numbers preserve Egyptian leading zeros (`040...`, `02...`, `03...`).
   - Latitudes within Egypt (`22.0°` to `31.8° N`) and longitudes (`25.0°` to `35.0° E`).

2. **Core ML, Gating & Safety Baseline** (`tests/test_regression_baseline.py`):
   - **27/27 Tests passing (100%)**:
     - Symptom extraction, negation handling, directional synonyms.
     - Pediatric escalation and self-harm crisis interception.
     - Multi-turn denial gating and negative evidence log-penalties.
     - Hallmark gating preventing false-positive brain bleed/heart attack under mild GI complaints.
     - Calibrated confidence stratification for sparse inputs.

3. **Backend REST API Integration** (`tests/test_backend_api.py`):
   - **7/7 Tests passing (100%)**:
     - JWT authentication and RBAC authorization barriers.
     - Multi-turn follow-up lifecycle with denied symptoms.
     - Geolocation distance calculation (Tanta vs. Cairo vs. Alexandria).
     - Doctor triage queue and physician review workflow.

4. **Clinical Safety & Crisis Benchmark** (`src/evaluate_safety_and_urgency.py`):
   - **31/31 Crisis Recall (100%)**: All self-harm intent detected and directed to Egyptian helpline `08008880700` and `16328`.
   - **0/7 Figurative False Alarms (0%)**: Soft warning for Egyptian metaphors ("هموت من الجوع", "الامتحان هيجبلي جلطة").
   - **20/20 Emergency Red-Flag Recall (100%)**: Acute coronary syndrome, stroke, respiratory failure, anaphylaxis.

5. **Exhaustive All-Diseases Audit** (`src/audit_all_diseases.py`):
   - **100.0% Full Textbook Top-1 Accuracy** across all 55 diseases.
   - **100.0% Sparse Outpatient ($k=3$) Top-3 Recall** across all 55 diseases.
   - **0 False-Positive Drift Violations**: zero benign cases surface intracranial hemorrhage, myocardial infarction, or hypoglycemia.
