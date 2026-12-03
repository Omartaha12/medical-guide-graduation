# دليلك الطبي — Medical Guide (Nile Delta & Egypt)

**AI-Powered Clinical Decision-Support, Multi-Modal Document/Radiology Triage & Geo-Spatial Provider Navigation**  
**نظام دعم القرار السريري بالذكاء الاصطناعي وفرز الأعراض والملاحة الطبية في الدلتا ومصر**  
*Graduation Project — Faculty of Computer Science & Artificial Intelligence (Tanta, Egypt)*

> ⚠️ **CLINICAL DISCLAIMER / إخلاء مسؤولية طبية:**  
> This system is an academic Clinical Decision-Support System (CDSS) for **guidance only** and is **NOT** a medical diagnosis. For acute emergencies, call the Egyptian Ambulance Authority (**123**) or go to the nearest emergency hospital immediately. Mental Health & Addiction Crisis Hotline: **16328**.  
> هذا النظام أداة استرشادية أكاديمية لدعم القرار الطبي **فقط** ولا يُعد تشخيصاً طبياً نهائياً. في حالات الطوارئ الحرجة يُرجى الاتصال بالإسعاف (**123**) أو التوجه لأقرب قسم طوارئ فوراً. الخط الساخن للصحة النفسية: **16328**.

---

## 🌟 Core System Architecture & AI Pipelines | المعمارية والأنظمة الذكية

### 1. Bilingual Symptom Triage & ML Pipeline | فرز الأعراض والتشخيص التفريقي
- **Model & Dataset (`MultinomialNB`, `alpha=0.25`):** Trained on **6,126** clean deduplicated clinical rows (**4,736** training / **1,390** held-out test via zero-leakage `GroupShuffleSplit`) spanning **55 canonical diseases** $\times$ **141 binary symptom features** combining curated clinical templates with external clinical datasets (DDXPlus, Extensive Clean Clinical Dataset, HuggingFace Symptom-to-Disease Narratives).
- **Egyptian Arabic / MSA / English NLU:** **1,506+** dialectal/MSA/English lexicon mappings with negation guards (`"مفيش سخونية"` vs `"مش قادر اتنفس"`) and directional synonym expansion.
- **Deterministic Urgency & Crisis Engine (`UrgencyEngine`):** Immediate rule-based red-flag interception (`Emergency`, `Important`, `Normal`) and crisis hotline guidance (**123** / **16328**).
- **Smart Follow-Up Gate & Temporary Home Care:** Triggers discriminative follow-up questions when `< 3` concepts are detected, and attaches non-drug temporary self-care tips + ER warning signs (`data/reference/condition_self_care.json`) across all 55 diseases — **strictly suppressed** (`[]`) on emergencies.
- **Benchmark Metrics *(evaluated on synthetic + integrated clinical data)*:** **76.12% Top-1** / **85.54% Top-3** full accuracy, **ECE = 0.0899**, **0%** train-test overlap.

### 2. Two-Stage Chest X-Ray Radiology Pipeline | نظام الأشعة السينية للصدر على مرحلتين
- **Stage 1 — Modality Safety Router (`RadiologyModalityRouter`):** Deterministic radiographic gating inspecting anatomical/visual features strictly in memory (`io.BytesIO`, zero disk persistence) to accept authentic Chest X-Rays (`chest_xray`) and safely block out-of-domain scans (`unsupported_scan`: MRI, musculoskeletal bone X-rays, ultrasound, or non-medical photos).
- **Stage 2 — Thoracic Pathology Screening & Grad-CAM (`ChestXRaySpecialist`):** Runs pretrained `torchxrayvision` (`densenet121-res224-all`) on CPU with in-memory **Grad-CAM** heatmap localization across 18 thoracic indicators, reporting **categorical screening tiers** (`High`, `Moderate`, `Low`) rather than raw percentages or definitive diagnoses.

### 3. Prescription & Lab Report Vision OCR Pipeline | تحليل الروشتات والتحاليل الطبية
- **Dual-Engine In-Memory OCR (`GeminiOCRExtractor` + `RapidOCR`):** Extracts handwritten Arabic/English prescriptions and printed lab reports via **Google Gemini Vision (`google-genai`)** when configured, with automatic offline fallback to **RapidOCR**. Zero patient files touch disk (`backend/uploads/` remains empty).
- **Real Egyptian Pharmacy Formulary (`28,973` Drug Brands):** Matched via strict fuzzy token/brand logic (excluding cosmetics, beauty products, and gummies) against **28,973** real Egyptian brand entries (**17,630** unique base names, **7,793** active ingredients in `data/reference/egyptian_drugs_master.csv`).
- **Clinical Lab Reference Matching:** Compares extracted biomarkers against `data/reference/lab_reference_ranges.csv` (Harrison's / Tietz textbook adult ranges).

### 4. Delta Doctors Directory & Live Egypt OSM Lookup | دليل أطباء الدلتا وخرائط مصر الحية
- **696 Merged Reference Records (`744` SQLite DB Providers):** Cleanly integrates **619 deduplicated Delta private clinic doctors** from `Tabibak_Doctors_Dataset.xlsx` (**Tanta**: 108, **Shebin El-Kom**: 112, **Menouf**: 104, **Banha**: 103, **El-Mahalla El-Kubra**: 96, **Berket El-Sabaa**: 96; consolidated from 19 raw specialties into **13 canonical specialties**) alongside verified public/university Tanta hospitals. Exposes consultation fees (`fees`), sub-specialty tags (`sub_specialty_tags`), review highlights (`reviews_highlights`), and exact Haversine GPS sorting (`2 Private Clinics + 1 Hospital` triage rule).
- **Nationwide Live OpenStreetMap Overpass Lookup (`LiveOSMProviderService`):** Patients anywhere else in Egypt (Cairo, Alexandria, Mansoura, Zagazig, Assiut, or GPS coordinates) query the free OpenStreetMap Overpass API (`timeout=6s`, `5km`–`8km` radius, veterinary/pharmacy exclusion, 24h grid-cell TTL cache), with automatic fallback to the verified local Tanta directory when `< 3` matches or offline.

---

## 🛠️ Technology Stack | التقنيات المستخدمة

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS, Lucide Icons, Full AR (`RTL`) / EN (`LTR`) i18n |
| **Backend API** | FastAPI, SQLAlchemy ORM, SQLite (additive migrations), Pydantic v2, JWT Bearer Auth (`PyJWT`, `bcrypt`) |
| **ML & Vision** | `scikit-learn` (`MultinomialNB`), `torch` / `torchvision` / `torchxrayvision` (`densenet121-res224-all`), `OpenCV`, `RapidOCR`, `google-genai`, `RapidFuzz` |
| **Geolocation** | Haversine distance engine + OpenStreetMap Overpass API + Tabibak Delta Directory |
| **Testing** | `pytest` (**73 automated tests** across API, ML/urgency, security, radiology, OCR, live OSM, and Delta providers) |

---

## 🚀 Local Setup Guide | خطوات التشغيل المحلي

### 1. Prerequisites | المتطلبات
- **Python 3.10 – 3.12**
- **Node.js 18+ & npm**
- **Git**

### 2. Backend Setup | إعداد الخادم الخلفي
```bash
git clone <your-private-repo-url>
cd medical-guide

# Create & activate virtual environment
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS / Linux:
# source venv/bin/activate

# Install pinned dependencies
pip install -r requirements.txt

# Configure local environment safely (NEVER commit backend/.env)
cp backend/.env.example backend/.env
# Optional: set your GEMINI_API_KEY inside backend/.env

# Seed SQLite database (696 reference rows + verified Tanta/Delta directory + demo users)
python backend/seed.py

# Start FastAPI server (http://127.0.0.1:8000/docs)
python -m uvicorn backend.app.main:app --port 8000 --host 127.0.0.1
```

### 3. Frontend Setup | إعداد واجهة المستخدم
```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```
Open `http://127.0.0.1:5173` in your browser.

---

## 🧪 Verification & Quality Checks | الاختبارات والتحقق

Run the full automated test suite and frontend production build before pushing changes:

```bash
# Run all 73 backend, ML, security, radiology, OCR, and Delta provider tests
pytest -v

# Verify TypeScript compilation & Vite production build
cd frontend
npm run build
```

### Key Documentation Files | ملفات التوثيق
- [`docs/DATA_QUALITY_REPORT.md`](docs/DATA_QUALITY_REPORT.md) — Clinical dataset expansion, Egyptian drug formulary, and Tabibak Delta Doctors ETL quality audit.
- [`docs/MODEL_BENCHMARK_REPORT.md`](docs/MODEL_BENCHMARK_REPORT.md) — Calibrated classifier comparison and anti-leakage `GroupShuffleSplit` metrics.
- [`docs/API.md`](docs/API.md) — FastAPI REST endpoints reference.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — System design and service boundaries.
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — Team Git workflow, branch protection, and secret safety guidelines.
