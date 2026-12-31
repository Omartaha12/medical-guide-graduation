<div align="center">

<img src="mobile/assets/images/ebn_el_nil_icon.png" alt="Ebn El Nil App Icon" width="112" />

# ابن النيل | Ebn El Nil — Medical Guide

**Bilingual Clinical Decision-Support, Multi-Modality Radiology Screening, Prescription OCR & Geolocation Healthcare Navigation Platform**

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.162-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-7.0-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Flutter](https://img.shields.io/badge/Flutter-3.50-02569B?logo=flutter&logoColor=white)](https://flutter.dev/)
[![PyTorch](https://img.shields.io/badge/PyTorch-CPU_2.15-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9-F7931E?logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![Docker](https://img.shields.io/badge/Docker-Spaces_SDK-2496ED?logo=docker&logoColor=white)](Dockerfile)
[![CI/CD](https://img.shields.io/badge/GitHub_Actions-Android_APK-2088FF?logo=githubactions&logoColor=white)](.github/workflows/build_android_apk.yml)

</div>

> **CLINICAL & ACADEMIC DISCLAIMER | إخلاء مسؤولية طبية:**  
> This software is an academic **Clinical Decision-Support System (CDSS)** built as a Graduation Project (Faculty of Computer Science & Artificial Intelligence, Tanta, Egypt). It provides preliminary informational guidance only and is **NOT** a substitute for qualified medical diagnosis or treatment. For life-threatening emergencies in Egypt, call **123** (Ambulance) immediately; for mental health & addiction support, call **16328**.

---

## Overview & Key Features

**Ebn El Nil (ابن النيل — Medical Guide)** unifies four end-to-end AI, NLP, computer vision, and geo-spatial clinical pipelines behind a stateless **FastAPI** backend serving both a **React + TypeScript** web portal and a **Flutter** Android application:

### 1. Bilingual Egyptian Arabic & English Symptom Triage
- **Calibrated Differential Classifier:** Deployed `MultinomialNB (alpha=0.25)` trained on **6,126 deduplicated clinical cases** (`4,736` train / `1,390` held-out test partitioned via `GroupShuffleSplit` with **0.00% feature-vector overlap**) spanning **55 canonical diseases**, **141 binary symptom features**, and **17 medical specialties** (`data/processed/disease_map.csv`).
- **Egyptian Dialect NLU & Negation Handling:** Normalizes colloquial Egyptian Arabic (`العامية المصرية`), Modern Standard Arabic, and English across **1,506+ lexicon mappings** with explicit negation guards (distinguishing negated symptoms like `"مفيش سخونية"` from dyspnea expressions like `"مش قادر اتنفس"`) and directional symptom expansion.
- **Safety-First Deterministic Urgency & Follow-Ups:** `UrgencyEngine` immediately intercepts red-flag presentations (cardiac chest pain, stroke deficits, anaphylaxis, acute self-harm crisis hotlines `123` / `16328`). Sparse presentations (`< 3` medical concepts) trigger discriminative Yes/No follow-up questions before ranking Top-3 candidates with qualitative confidence tiers (`High`, `Medium`, `Low`) and non-drug home-care tips (*strictly suppressed* on emergencies).

### 2. OOP Multi-Modality Radiology Router & Grad-CAM Explainability
- **Stage 1 — Vision Safety Router (`RadiologyModalityRouter`):** Inspects uploads strictly in memory (`io.BytesIO`, zero disk persistence) and routes verified scans to `'chest_xray'`, `'brain_mri'`, or `'bone_xray'`, while rejecting out-of-domain photos safely (`status: "not_available"`).
- **Stage 2 — Specialist Screening Factory (`RadiologySpecialistFactory`):**
  - `ChestXRaySpecialist`: Runs pretrained `torchxrayvision` (`densenet121-res224-all`) in CPU evaluation mode across **18 thoracic indicators** with in-memory **Grad-CAM** lung-field overlay.
  - `BrainMRISpecialist` & `BoneXRaySpecialist`: Run pretrained PyTorch **MobileNetV3-Small** feature extractors with anatomical structural cues and in-memory Grad-CAM visual attention overlays.

### 3. In-Memory Prescription & Laboratory OCR
- **Dual-Engine Vision OCR:** Uses **Google Gemini Vision (`google-genai`)** for cursive/handwritten Egyptian prescriptions (expanding local shorthand like `"N. spr."`, `"cp."`, `"كل ١٢ س"`) when `GEMINI_API_KEY` is configured, with immediate offline fallback to **`rapidocr-onnxruntime`** (`io.BytesIO` memory-only pipeline; zero patient images stored on disk).
- **Egyptian Pharmaceutical Formulary (`28,973` Drug Brands):** Fuzzy-matches extracted medications via `rapidfuzz` (stripping strength/form noise and filtering non-drug cosmetics) against **28,973** real Egyptian commercial drug records (`17,630` normalized base brands and **7,793** active ingredients in `data/reference/egyptian_drugs_master.csv`).
- **Lab Reference Comparison:** Compares extracted lab biomarkers against structured clinical adult ranges (`data/reference/lab_reference_ranges.csv`) with `High`, `Normal`, and `Low` indicators.

### 4. Healthcare Directory & Live Nationwide Egypt OSM Lookup
- **Curated Tanta & Nile Delta Directory:** Merges **696 CSV provider records** (`744` seeded SQLite records) — combining **77 verified local Tanta/hospital entries** (`75+` baseline verified public/university facilities & clinics) with **619 deduplicated Delta private clinics** across Tanta (`180` total Tanta listings), Shebin El-Kom, Menouf, Banha, El-Mahalla El-Kubra, and Berket El-Sabaa consolidated across **13 canonical clinic specialties**, including consultation fees, sub-specialty tags, and Haversine GPS sorting (`2 Private Clinics + 1 Hospital` triage rule).
- **Live OpenStreetMap Overpass Integration (`LiveOSMProviderService`):** Dynamically queries real hospitals and clinics within a `5km–8km` radius anywhere in Egypt (`timeout=6s`, veterinary/pharmacy/dental exclusion, 24h grid-cell TTL cache), seamlessly falling back to the verified local Tanta directory when offline.

### 5. Multi-Client Architecture (React Web + Flutter Mobile)
- **Web Portal (`frontend/`):** React 19 + TypeScript + Tailwind CSS + Vite 8 application with instant `AR (RTL) / EN (LTR)` switching, Patient Intake & Clinical Dossier, Split-Pane Radiology/Prescription Viewer, Leaflet maps, and a Physician Clinical Review Dashboard.
- **Android Mobile App (`mobile/`):** Clean OOP Flutter app featuring adaptive **Nile Blue/Teal Light & Dark Mode** with an animated curved Nile Wave header, **Egyptian Arabic (`ar_EG`) voice symptom input**, 2-button quick-dial emergency bar (**123** / **122**), visual anatomical organ-system grid, red-flag emergency actions, formatted doctor summary sharing, runtime-configurable API Server URL, and automated CI APK builds.

---

## System Architecture

```mermaid
flowchart TB
    subgraph Clients["Multi-Client Layer"]
        WEB["React 19 + TypeScript Web App<br/>(AR RTL / EN LTR • Leaflet • Doctor Portal)"]
        MOB["Flutter Mobile App (Ebn El Nil)<br/>(Nile Light/Dark • ar_EG Voice • 123/122 Dial)"]
    end

    subgraph API["FastAPI Backend (/api/v1)"]
        GW["REST Controllers & Pydantic v2 Validation<br/>(JWT Auth • Zero-Disk io.BytesIO Upload Guard)"]
    end

    subgraph Core["AI, Vision & Geo-Spatial Services"]
        NLP["Symptom Triage Service<br/>(1,506+ Dialect Lexicon • MultinomialNB α=0.25 • UrgencyEngine)"]
        RAD["OOP Radiology Orchestrator<br/>(Stage 1 Modality Router → DenseNet121 / MobileNetV3 + Grad-CAM)"]
        OCR["In-Memory Document OCR<br/>(Gemini Vision → RapidOCR Fallback • 28,973 Egyptian Drugs)"]
        GEO["Provider Referral Engine<br/>(Haversine 2+1 Ranking • Live OSM Overpass API)"]
    end

    subgraph Data["Persistence & Model Artifacts"]
        DB[("SQLite (Local Default)<br/>PostgreSQL (Production)")]
        ART[("Joblib ML Models & 55-Disease Maps<br/>CPU PyTorch Weights • Delta Provider CSVs")]
    end

    WEB -->|HTTPS / JSON| GW
    MOB -->|Dio REST & Multipart| GW
    GW --> NLP
    GW --> RAD
    GW --> OCR
    GW --> GEO
    NLP --> ART
    RAD --> ART
    OCR --> ART
    GEO --> DB
    GW --> DB
```

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Web Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS v4, Leaflet / React-Leaflet, Lucide Icons, AR/EN i18n |
| **Mobile App** | Flutter 3.50 (Dart), Provider, Dio, `flutter_secure_storage`, `shared_preferences`, `speech_to_text`, `geolocator`, `image_picker`, `url_launcher` |
| **Backend API** | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2, PyJWT, PBKDF2-HMAC-SHA256 password hashing |
| **ML & NLP** | `scikit-learn` (`MultinomialNB`), `pandas`, `numpy`, `scipy`, `joblib`, Egyptian Arabic/MSA/English rule-based NLU |
| **Vision & OCR** | PyTorch (CPU), TorchVision (`MobileNetV3-Small`), `torchxrayvision` (`densenet121-res224-all`), OpenCV, Grad-CAM, `google-genai`, `rapidocr-onnxruntime`, `rapidfuzz` |
| **Database & Geo** | SQLite (zero-config local default) / PostgreSQL (`psycopg2-binary`), Haversine GPS engine, OpenStreetMap Overpass API |
| **Deployment & CI/CD** | Docker (Hugging Face Spaces compatible), GitHub Actions (`build-android-apk` CI), `pytest` & `flutter test` |

---

## Model & Dataset Benchmarks

> **Benchmark Data Basis:** Triage benchmarks below are **evaluated on synthetic + integrated external clinical datasets** (`4,736` train / `1,390` held-out test rows from `GroupShuffleSplit`, **0.00% exact train-test overlap**) across all **55 canonical diseases**. See [`docs/MODEL_BENCHMARK_REPORT.md`](docs/MODEL_BENCHMARK_REPORT.md) and [`docs/DATA_QUALITY_REPORT.md`](docs/DATA_QUALITY_REPORT.md) for full methodology and per-disease support.

| Model Architecture | Top-1 Acc | Full Top-3 | $k=2$ Top-3 | $k=3$ Top-3 | Brier Score | ECE (Calibration) | Production Role |
|---|---|---|---|---|---|---|---|
| **`MultinomialNB (alpha=0.25)`** | **76.12%** | **85.54%** | **73.81%** | **83.17%** | **0.3658** | **0.0899** | **Deployed Production Champion** (lowest calibration error among lightweight models, `<1 MB`, zero custom pickling) |
| `LogisticRegression (L2)` | 78.63% | 91.37% | 67.84% | 81.73% | 0.3325 | 0.0594 | Benchmarked baseline candidate |
| `MLPClassifier (Neural Net)` | 77.84% | 92.30% | 70.29% | 83.67% | 0.3354 | 0.0688 | Benchmarked neural comparison |
| `RandomForest (n=200)` | 68.99% | 82.59% | 56.26% | 70.22% | 0.7140 | 0.4607 | Excluded due to overconfident calibration drift |

**Key Domain Artifacts Verified in Repository:**
- **Clinical Symptom Dataset:** `6,126` deduplicated cases × `141` features across `55` conditions & `17` canonical specialties ([`docs/DATA_QUALITY_REPORT.md`](docs/DATA_QUALITY_REPORT.md)).
- **Egyptian Pharmacy Formulary:** `28,973` real drug brands / `17,630` unique base names / `7,793` active ingredients (`data/reference/egyptian_drugs_master.csv`).
- **Automated Verification:** `77` backend/ML/radiology/security tests (`pytest`) + `12` Flutter unit/widget tests (`flutter test`) + automated APK release build workflow.

---

## Visual Showcase & Analytics

<div align="center">

| System Confusion Matrix (55 Diseases) | Mobile App Brand Icon |
|---|---|
| <img src="docs/confusion_matrix.png" alt="Confusion Matrix across 55 Clinical Conditions" width="480" /> | <img src="mobile/assets/images/ebn_el_nil_icon.png" alt="Ebn El Nil Launcher Icon" width="180" /> |

</div>

**UI Screenshot Slots (`docs/screenshots/`):** Capture live demo renders into the following paths when preparing release notes or portfolio showcases:
- `docs/screenshots/web-triage-ar.png` — Arabic RTL symptom triage dossier & Leaflet clinic recommendations
- `docs/screenshots/web-radiology-gradcam.png` — Split-pane Chest X-Ray & Grad-CAM attention heatmap viewer
- `docs/screenshots/mobile-light-mode.png` — Flutter Nile Light Mode (wave header, 123/122 bar, body-system organ grid)
- `docs/screenshots/mobile-dark-mode.png` — Flutter Midnight Nile Dark Mode

---

## Quick Start & Deployment

### 1. Local Backend + Web Setup

```bash
# Clone the repository
git clone https://github.com/Omartaha12/medical-guide-graduation.git
cd medical-guide-graduation

# Create and activate Python environment (Python 3.11 recommended)
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# Install Python backend & ML dependencies
pip install -r requirements.txt

# Configure local environment (NEVER commit backend/.env)
cp backend/.env.example backend/.env
# Optional: set GEMINI_API_KEY in backend/.env for handwritten prescription OCR
# (Offline RapidOCR fallback runs automatically without an API key)

# Initialize & seed SQLite database
python backend/seed.py

# Start FastAPI server (Swagger UI available at http://127.0.0.1:8000/docs)
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, launch the React web interface:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1
# Open http://127.0.0.1:5173
```

### 2. Flutter Android App (`mobile/`)

```bash
cd mobile
flutter pub get
flutter analyze
flutter test

# Run in Chrome web preview (connects to http://127.0.0.1:8000/api/v1 by default)
flutter run -d chrome

# Or build a release Android APK (connects to custom LAN IP or hosted API via in-app Server Settings)
flutter build apk --release
```

### 3. Docker Container Deployment (FastAPI + Pre-Cached ML/Radiology Weights)

The root [`Dockerfile`](Dockerfile) builds a self-contained non-root CPU container targeting port `7860` (compatible with Hugging Face Spaces Docker SDK or standard cloud VMs):

```bash
# Build production API image (pre-seeds DB and caches DenseNet121 / MobileNetV3 weights)
docker build -t ebn-el-nil-api .

# Run container locally
docker run -d -p 7860:7860 \
  -e DEMO_MODE=false \
  -e JWT_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')" \
  -e GEMINI_API_KEY="your_optional_gemini_key" \
  ebn-el-nil-api
```

### 4. Automated CI/CD (GitHub Actions)

Every push affecting `mobile/**` (or manual `workflow_dispatch`) triggers [`.github/workflows/build_android_apk.yml`](.github/workflows/build_android_apk.yml) (`Build Ebn El Nil Android APK`), which runs `flutter pub get`, `flutter analyze`, `flutter test`, and uploads the signed/release `ebn-el-nil-android-apk` artifact (`app-release.apk`).

---

## Documentation Index

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Service boundaries, ML/OCR/Geo orchestration, and security model
- [`docs/API.md`](docs/API.md) — Complete REST endpoint specifications
- [`docs/FLUTTER_API_CONTRACT.md`](docs/FLUTTER_API_CONTRACT.md) — Typed Dart contract & multipart endpoints for mobile integration
- [`docs/DATA_QUALITY_REPORT.md`](docs/DATA_QUALITY_REPORT.md) — Clinical symptom integration, 28,973-drug formulary, and Delta directory ETL audit
- [`docs/MODEL_BENCHMARK_REPORT.md`](docs/MODEL_BENCHMARK_REPORT.md) — Zero-leakage benchmark comparisons and probability calibration metrics
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — Branching workflow, PR guidelines, and test verification steps

---

## Future Work (Production Roadmap)

- **Managed Relational Persistence:** Enable multi-replica PostgreSQL deployments via `DATABASE_URL=postgresql+psycopg2://...` (connection pre-pinging & pooling already implemented in [`backend/app/db/session.py`](backend/app/db/session.py)) paired with Alembic schema migrations.
- **Distributed Inference Workers:** Offload TorchXRayVision Grad-CAM rendering and high-volume OCR batches onto asynchronous **Celery + Redis** GPU/CPU workers so FastAPI API threads stay sub-10ms responsive under concurrency.
- **Encrypted Object Storage & Auditing:** Integrate encrypted, time-limited **S3 / Cloudflare R2** buckets strictly when patients explicitly consent to longitudinal medical archive retention (while keeping zero-storage `io.BytesIO` ephemeral mode as the privacy-first default).
- **Prospective Clinical EHR Validation:** Conduct IRB-approved retrospective & prospective accuracy audits across Tanta University Hospital outpatient clinics prior to regulated clinical pilot rollout.
