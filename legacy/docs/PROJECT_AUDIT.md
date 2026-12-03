# Medical Guide — Comprehensive Project Audit

**Date:** October 28, 2026  
**Auditor:** Senior Full-Stack & ML Engineering Team  
**Scope:** Complete repository inspection (ML models, training pipelines, data schemas, frontend, tests, docs)

---

## 1. Executive Summary

The **Medical Guide** project is a medical symptom-guidance application designed for Tanta, Egypt. The core intellectual property and value of the project lie in its **rule-guided clinical decision support pipeline** (`src/predict.py`, `src/extract_symptoms.py`, `src/urgency_engine.py`), which couples an Egyptian-Arabic/English symptom extractor with a calibrated Multinomial Naive Bayes classifier ($T=0.545$) and a multi-tier urgency engine.

The system is intended solely for **symptom guidance, NOT definitive medical diagnosis**.

While the clinical and safety logic is well-conceived with 100% red-flag emergency recall in benchmarks, several technical risks, data integrity bugs, and architectural limitations were identified during this audit.

---

## 2. Architecture & File Inventory

```text
medical-guide/
├── app.py                            # Streamlit web application (656 lines)
├── requirements.txt                  # Python dependencies
├── README.md                         # Project documentation and deployment guide
├── HANDOFF.md                        # Team handoff documentation
├── .gitignore                        # Git ignore rules
├── data/
│   ├── raw/
│   │   ├── doctors_raw.csv           # 59 sample doctors in Tanta (leading zeros intact)
│   │   ├── symptoms_raw.csv          # 530 rows of bilingual symptom training samples (53 diseases)
│   │   └── Symptom-severity/         # Kaggle source dataset (4920 rows, 41 diseases)
│   │       ├── dataset.csv
│   │       ├── Symptom-severity.csv
│   │       ├── symptom_Description.csv
│   │       └── symptom_precaution.csv
│   ├── processed/
│   │   ├── disease_map.csv           # 42 rows (41 Kaggle diseases mapped to specialty & urgency)
│   │   ├── doctors_clean.csv         # 59 sample doctors (phone bug: leading zero lost)
│   │   ├── symptoms_clean.csv        # 530 rows normalized bilingual symptoms (53 diseases)
│   │   ├── symptoms_list.csv         # 131 unique feature names
│   │   ├── symptoms_multihot.csv     # 304 deduplicated unique binary vectors (41 diseases)
│   │   ├── symptom_groups.csv        # 20 directional & bidirectional synonym mappings
│   │   ├── symptom_lexicon.csv       # 916 bilingual phrase-to-symptom trigger entries
│   │   └── symptom_severity_clean.csv# 132 symptom weights (1-7 scale)
│   └── templates/
│       ├── allowed_specialties.csv   # 22 approved clinical specialties (English/Arabic)
│       └── doctors_template.csv      # Data collection template for field researchers
├── models/
│   ├── disease_classifier.joblib     # MultinomialNB classifier artifact
│   ├── disease_classes.joblib        # 41 target disease labels
│   ├── feature_names.joblib          # 131 symptom feature column names
│   ├── specialty_model.joblib        # Legacy/alternative specialty model
│   ├── urgency_model.joblib          # Legacy TF-IDF urgency classifier
│   └── emergency_keywords.joblib     # Legacy emergency keyword list
├── src/
│   ├── predict.py                    # 9-step clinical prediction pipeline
│   ├── extract_symptoms.py           # Bilingual symptom extractor + follow-up selector
│   ├── urgency_engine.py             # 4-tier urgency engine (red flags + severity + pediatric)
│   ├── train_disease.py              # Stratified 4-fold CV training script for disease models
│   ├── evaluate_partial.py           # Partial symptom input robustness evaluation (k=1..5)
│   ├── evaluate_safety_and_urgency.py# 40-case urgency suite + 37-case crisis test suite
│   ├── clean_dataset.py              # Raw Kaggle dataset deduplication (4920 -> 304 rows)
│   ├── data_prep.py                  # Cleaning script for raw symptoms and doctors
│   ├── collect_doctors.py            # Generates baseline sample doctor entries
│   ├── expand_symptoms.py            # Generates 53-disease bilingual training data
│   ├── generate_lexicon.py           # Builds 916-row phrase trigger dictionary
│   ├── train_urgency.py              # Unused experimental TF-IDF urgency trainer
│   └── validate_doctors.py           # Schema and specialty validator for doctor data
├── tests/
│   ├── run_urgency_tests.py          # Benchmark test harness (25 cases)
│   ├── check_urgency_breakdown.py    # Diagnostic script for urgency tier activation
│   ├── urgency_cases.csv             # 25 benchmark test cases (15 Emergency, 10 Important)
│   └── urgency_cases_human.csv       # Empty template for manual clinical cases
└── docs/
    ├── evaluation.md                 # Academic evaluation and metrics documentation
    ├── defense_questions.md          # 15 bilingual viva defense question-answers
    └── confusion_matrix.png          # Cross-validation confusion matrix visualization
```

---

## 3. Existing Features & Verified Capabilities

1. **Safety Interception (Self-Harm):**
   * High-priority regex/keyword matching for self-harm and crisis phrases (`عايز اخلص من حياتي`, suicidal intent).
   * Short-circuits the pipeline immediately, suppresses all disease predictions, and displays the Egyptian Mental Health Hotline (**16328**) and ambulance instructions.
2. **Egyptian Dialect Figurative Idiom Handling:**
   * Detects colloquial hyperbolic expressions (`هموت من الجوع`, `ميت في جلدي`) without triggering false emergency alerts.
3. **Psychiatry Domain Routing:**
   * Detects purely psychiatric complaints (`depression`, `hearing voices`) and routes patients directly to psychiatric specialists rather than suggesting physical diseases.
4. **Pediatric Escalation:**
   * Detects pediatric context (`طفلي`, `infant`, `baby`) and escalates symptoms such as high fever or respiratory distress by +1 urgency tier or directly to emergency.
5. **Symptom Extraction:**
   * Arabic text normalization (alef, yaa, teh marbuta, diacritic removal).
   * Exact phrase matching (longest-match first) over 916 bilingual phrases.
   * Negation handling (e.g., `مفيش ترجيع ولا دوخة`) preventing false-positive symptom activations.
   * Directional synonym expansion (e.g., specific joint pain $\to$ general joint pain).
6. **Information-Theoretic Follow-Up Questioning:**
   * If fewer than 3 unique symptom concepts are detected, the system withholds disease prediction and ranks candidate follow-up questions using candidate class variance.
7. **Calibrated Prediction:**
   * Multinomial Naive Bayes evaluated via 4-fold cross-validation.
   * Softmax temperature scaling ($T=0.545$) yielding calibrated High ($\ge 0.65$), Medium ($0.35-0.64$), and Low ($<0.35$) qualitative confidence tiers.
8. **Multi-Tier Urgency Engine:**
   * **Tier A:** Disease baseline urgency from `disease_map.csv`.
   * **Tier B:** 87 critical emergency red-flag patterns (chest pain, stroke symptoms, acute respiratory distress, severe bleeding). Always forces **Emergency** level.
   * **Tier C:** Maximum symptom severity weighting (scale 1–7).
   * **Tier D:** Pediatric vulnerability escalation.
9. **Tanta Doctor & Hospital Directory:**
   * Filters verified and sample healthcare facilities by mapped specialty and urgency.

---

## 4. Identified Bugs, Anomalies, and Technical Risks

### A. Data Integrity Issues
* **Phone Number Data Loss (Leading Zero):**
  * In `data/raw/doctors_raw.csv`, phone numbers are stored as strings with leading zeros (`0403317600`, `01001234567`).
  * In `src/data_prep.py`, `pd.read_csv()` infers numeric types, casting phone numbers to integers (`403317600`, `1001234567`). This breaks standard dialing and SMS links.
* **The 53-Disease vs. 41-Disease Mismatch:**
  * `data/processed/symptoms_multihot.csv` (and `models/disease_classifier.joblib`) contains **41 diseases** originating from the Kaggle dataset.
  * `data/processed/disease_map.csv` contains mappings for these **41 diseases** (plus 1 casing quirk).
  * `data/raw/symptoms_raw.csv` and `data/processed/symptoms_clean.csv` contain **53 diseases** generated by `expand_symptoms.py` (including conditions like Appendicitis, Stroke, Depression, Flu, Sinusitis).
  * The production classifier was trained on the 41-disease dataset, so free-text inputs for the 12 additional diseases fall back to nearest matches or out-of-scope handling.
* **Spelling and Casing Inconsistencies:**
  * Row 42 in `disease_map.csv`: `hepatitis A` (lowercase `h`), whereas others are Title Case (`Hepatitis B`, etc.).
  * Kaggle dataset typos: `Peptic ulcer diseae`, `Osteoarthristis`, `Paroymsal  Positional Vertigo`, `Dimorphic hemmorhoids(piles)`.
  * In `predict.py`, brittle string hacks like `if target_disease == "Dimorphic hemorrhoids(piles)": target_disease = "Dimorphic hemmorhoids(piles)"` exist to patch mismatched spelling.
* **Symptom Severity Count Mismatch:**
  * `symptoms_list.csv` has 131 symptoms; `symptom_severity_clean.csv` has 132 rows (1 extra entry).

### B. Safety & Clinical Presentation Risks
* **Placeholder Emergency Notes in User-Facing UI:**
  * `app.py` lines 403, 448 and `predict.py` lines 74, 76 render strings like:
    `رقم الإسعاف المصري: 123 [يرجى التحقق من الرقم قبل العرض التجريبي]`
  * Developer reminder notes must not leak into user-facing production interfaces.
* **All Doctor Records Are Sample Data:**
  * All 59 entries in `doctors_clean.csv` have `is_sample=True`. While the hospitals (e.g., Tanta University Hospital) exist, doctor names and clinic phone numbers are synthetic examples.

### C. ML & Evaluation Inconsistencies
* **Hyperparameter Divergence in Random Forest:**
  * `train_disease.py`: `n_estimators=150, max_depth=16`
  * `evaluate_partial.py`: `n_estimators=100, max_depth=14`
  * While MultinomialNB is the selected production model, baseline evaluations must be identical.
* **Documentation Redundancies:**
  * `docs/evaluation.md` duplicates the confidence threshold bullet points at lines 52-58.
  * `src/evaluate_safety_and_urgency.py` (a 77-case clinical validation script) was completely omitted from the README and evaluation docs.
* **Dead / Legacy Code:**
  * `src/train_urgency.py` trains a TF-IDF urgency classifier that references a non-existent input path and produces unused model files (`models/urgency_model.joblib`). The production pipeline uses the rule-based `UrgencyEngine`.

### D. Architectural & Concurrency Risks
* **Thread-Safety & Global Singletons:**
  * `src/predict.py` initializes globals (`_extractor`, `_urgency_engine`, `_descriptions`, `_precautions`) via a lazy `_init_pipeline()` function without locks.
  * In a multi-worker ASGI server (FastAPI), this can cause race conditions or uninitialized access during concurrent requests.
* **Duplicated Code:**
  * `normalize_text` and compound negation pre-processing are duplicated in `src/extract_symptoms.py` and `src/urgency_engine.py`.

---

## 5. Dataset Inventory & Provenance

| Dataset File | Source / Provenance | Rows | Columns | Classes / Coverage | License / Status |
|---|---|---|---|---|---|
| `data/raw/Symptom-severity/dataset.csv` | Kaggle (Symptom-Disease Dataset) | 4,920 | 18 | 41 diseases | Open / Public Domain |
| `data/processed/symptoms_multihot.csv` | Deduplicated Kaggle dataset (`clean_dataset.py`) | 304 | 132 | 41 diseases, 131 symptoms | Derived research data |
| `data/processed/disease_map.csv` | Manual clinical mapping (Draft) | 42 | 4 | 41 diseases $\to$ 15 specialties | Internal project asset |
| `data/processed/symptom_lexicon.csv` | `generate_lexicon.py` | 916 | 2 | 131 symptoms $\to$ English/Egyptian phrases | Internal project asset |
| `data/processed/symptom_groups.csv` | Clinical synonym grouping | 20 | 5 | 7 symptom clusters | Internal project asset |
| `data/processed/doctors_clean.csv` | `collect_doctors.py` (synthetic) | 59 | 10 | 22 specialties in Tanta | Sample demo data (`is_sample=True`) |
| `data/processed/symptoms_clean.csv` | `expand_symptoms.py` | 529 | 4 | 53 diseases $\to$ 22 specialties | Synthetic NLP phrases |
| `tests/urgency_cases.csv` | Clinical emergency edge cases | 25 | 3 | 15 Emergency, 10 Important | Benchmark test suite |

---

## 6. Recommended Phased Implementation Plan

1. **Phase 1: Data Integrity, Safety & Regression Protection** (Current Phase)
   * Establish baseline regression tests for symptom extraction, prediction, follow-up, and urgency.
   * Fix phone number leading-zero loss across data pipeline.
   * Reconcile the 53 vs. 41 disease mismatch and document findings.
   * Canonicalize disease spelling/casing via backward-compatible mapping.
   * Clean UI emergency disclaimers (remove developer notes).
   * Unify Random Forest evaluation hyperparameters.
   * Extract shared normalization utilities and ensure thread-safe pipeline initialization.
   * Update documentation (`docs/evaluation.md`, `README.md`).
2. **Phase 2: Strict OOP & Domain Architecture**
   * Structure backend into Domain Models, Repositories, Services, and Schemas.
   * Encapsulate ML inference, symptom extraction, and urgency evaluation inside clean injectable service classes.
3. **Phase 3: FastAPI Backend & API Contracts**
   * Implement REST API with Pydantic v2 schemas and OpenAPI documentation.
   * Endpoints for authentication, patient assessment flow, doctor case review, and healthcare directory.
   * Implement secure demo credentials and role-based access control.
4. **Phase 4: Modern Responsive Frontend & UX Polish**
   * Implement complete Patient Journey (landing, symptom intake, follow-ups, results).
   * Implement complete Doctor Journey (case dashboard, triage filtering, clinical details).
   * Full bilingual support (Arabic RTL / English LTR).
5. **Phase 5: Full QA, Security Audit & Final Test Report**
   * End-to-end integration testing and automated test report generation (`docs/TEST_REPORT.md`).
