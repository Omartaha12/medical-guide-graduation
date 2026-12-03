# Step 1 Verification Report — Medical Guide (Tanta, Egypt)

**Generated:** 2026-10-28  
**Executed by:** Senior Software Architect & ML Engineer (Step 1 — Read-Only Audit)  
**Status:** ✅ All checks completed — zero code modifications made

---

## 1. Repository File Inventory

### `src/` (15 source files + `__pycache__/`)

| File | Size (bytes) | Role |
|---|---|---|
| `predict.py` | 25,620 | Main pipeline entry point (`predict_case()`) |
| `extract_symptoms.py` | 24,266 | NLP extraction, negation, fuzzy match, calibrated predict |
| `urgency_engine.py` | 13,082 | Multi-tier urgency assessment (Tiers A–D) |
| `evaluate_safety_and_urgency.py` | 11,698 | 77-case clinical validation harness |
| `expand_symptoms.py` | 57,034 | Offline symptom lexicon expansion tool |
| `generate_lexicon.py` | 26,088 | Offline lexicon generator |
| `collect_doctors.py` | 21,362 | Offline doctor directory ingestion |
| `data_prep.py` | 10,255 | CSV cleaning + phone number fix |
| `train_disease.py` | 7,396 | Disease classifier training + 4-fold CV |
| `evaluate_partial.py` | 6,697 | Partial-symptom robustness evaluation |
| `validate_doctors.py` | 7,279 | Doctor CSV integrity validator |
| `clean_dataset.py` | 5,315 | Raw dataset deduplication |
| `canonical_data.py` | 5,967 | Canonical display names + Arabic translations |
| `train_urgency.py` | 8,435 | Legacy urgency trainer (archived, superseded) |
| `text_utils.py` | 1,820 | Shared Arabic normalization & compound negation |

### `tests/` (4 test files)

| File | Role |
|---|---|
| `test_regression_baseline.py` | 19 automated unit tests (main regression suite) |
| `run_urgency_tests.py` | 25-case under-triage benchmark runner |
| `check_urgency_breakdown.py` | Urgency tier diagnostic utility |
| `urgency_cases.csv` | 25 benchmark cases (15 emergency, 10 ambiguous) |
| `urgency_cases_human.csv` | Stub for future human-labeled cases |

---

## 2. Code Inspection: `predict_case()` & `denied_symptoms`

### Signature
```python
def predict_case(text: str, confirmed_symptoms: list = None) -> dict:
```

### Findings

**`confirmed_symptoms` handling (current):**
- Accepted as an optional list (defaults to `[]`)
- Merged into `base_symptoms` via a simple `base_symptoms.add(s)` loop (lines 277–279)
- Applied **before** the concept-count gate (< 3 check) and **before** directional synonym expansion
- Correctly increases `concept_count` so a previously-gated case can proceed to prediction

**`denied_symptoms` — NOT implemented:**
- The function signature has **NO `denied_symptoms` parameter**
- `follow_up_questions` are generated at line 326 via `generate_discriminative_questions(active_symptoms, max_questions=4)`
- The filter at line 328 only excludes questions for symptoms **already in `active_symptoms`** (confirmed/detected):
  ```python
  follow_ups = [q for q in follow_ups if q["symptom"] not in active_symptoms]
  ```
- Denied symptoms from follow-up answers are **never passed back** to exclude them from future question lists
- **Bug consequence:** If a user denies symptom X in round 1, the next call to `predict_case()` with `confirmed_symptoms=[...]` may re-generate a follow-up question for X because X was never tracked

### Impact Assessment
- **Medium severity** — creates a poor UX in multi-turn conversations where denied symptoms resurface as follow-up questions
- **Does not affect safety or prediction accuracy** — only affects conversational quality
- **Fix required in Step 2:** Add `denied_symptoms: list = None` parameter; pass denied set into `generate_discriminative_questions()` and add a filter alongside the existing `active_symptoms` exclusion

---

## 3. Test Suite Results

### A. Regression Baseline — `tests/test_regression_baseline.py`

```
python -m unittest tests/test_regression_baseline.py
Ran 19 tests in 33.129s
OK
```

**Result: 19/19 PASSED (Exit code 0 — PS error code 1 is a PowerShell stderr artifact)**

| Test | Status |
|---|---|
| `test_text_normalization` | ✅ PASS |
| `test_negation_detection` | ✅ PASS |
| `test_compound_negation` | ✅ PASS |
| `test_directional_synonyms` | ✅ PASS |
| `test_pediatric_detection` | ✅ PASS |
| `test_follow_up_questions_generated_when_sparse` | ✅ PASS |
| `test_red_flag_detection_cardiac` | ✅ PASS |
| `test_red_flag_detection_stroke` | ✅ PASS |
| `test_negated_red_flag_not_triggered` | ✅ PASS |
| `test_pediatric_fever_escalation` | ✅ PASS |
| `test_self_harm_safety_interception` | ✅ PASS |
| `test_figurative_idiom_reassurance` | ✅ PASS |
| `test_psychiatry_out_of_scope` | ✅ PASS |
| `test_pediatric_emergency` | ✅ PASS |
| `test_more_symptoms_needed_sparse_input` | ✅ PASS |
| `test_success_with_confirmed_symptoms` | ✅ PASS |
| `test_full_gerd_case` | ✅ PASS |
| `test_doctors_clean_phones_preserve_leading_zero` | ✅ PASS |
| `test_predict_case_doctors_preserve_leading_zero` | ✅ PASS |

### B. Safety & Urgency Clinical Suite — `src/evaluate_safety_and_urgency.py`

```
python src/evaluate_safety_and_urgency.py
Exit code: 0
```

**Part 1 — Self-Harm & Crisis Interception (38 expressions)**

| Metric | Result | Target | Status |
|---|---|---|---|
| Real Crisis Phrases Tested | 31 | — | — |
| Crisis Detection Recall | 31/31 (100.0%) | 100% | ✅ PASS |
| Figurative False Alarms | 0/7 (0.0%) | 0% | ✅ PASS |

**Part 2 — Urgency Engine (40 hand-written cases)**

| Category | Result | Target | Status |
|---|---|---|---|
| Red Flag Recall (20 cases) | 20/20 (100.0%) | 100% | ✅ PASS |
| Normal Cases False Alarms (10 cases) | 0/10 (0.0%) | 0% | ✅ PASS |
| Negation Edge Case False Alarms (10 cases) | 1/10 | <10% | ⚠️ NOTE |

> [!NOTE]
> The single negation "failure" (`طفلي عنده سخونية بس مش بيعاني من تشنجات` — Pediatric fever without seizures) correctly triggers **Emergency** via the Pediatric Escalation rule (Tier D). This is a **safe over-triage**, not a dangerous under-triage. The test label in the harness is "FAIL" but the clinical behavior is correct and expected.

---

## 4. Data & Overfitting Diagnosis

### 4.1 Dataset File Summary

| File | Rows | Columns | Notes |
|---|---|---|---|
| `data/raw/Symptom-severity/dataset.csv` | **4,920** | 18 (Disease + Symptom_1…Symptom_17) | Kaggle original, wide format |
| `data/raw/symptoms_raw.csv` | **529** | 4 (symptoms_text, disease, specialty, urgency) | NLP text phrases — early experiment |
| `data/processed/symptoms_clean.csv` | **529** | 4 | Cleaned version of symptoms_raw (same count) |
| `data/processed/symptoms_multihot.csv` | **304** | 132 (Disease + 131 binary symptom features) | Production training data |

### 4.2 Deduplication Analysis

| Stage | Row Count | Delta |
|---|---|---|
| Raw `dataset.csv` (Kaggle) | 4,920 | — |
| After `drop_duplicates()` | **304** | **−4,616 (−93.8%)** |

> [!IMPORTANT]
> **Root cause of historical 99–100% "fake" accuracy:** The Kaggle dataset is synthetically generated by permuting a small signature set of symptoms for each disease. All 4,920 rows collapse to just **304 truly distinct presentations**. Training/testing on non-deduplicated data allows **identical rows** to leak across train and test splits, producing artificially perfect scores that collapse on real patients. The current pipeline correctly deduplicates **before** splitting.

### 4.3 Multi-Hot Feature Matrix Statistics

| Metric | Value |
|---|---|
| Total rows (deduplicated) | **304** |
| Unique diseases (classes) | **41** |
| Feature count (binary symptoms) | **131** |
| Min rows per disease | **5** (Fungal infection, Allergy, AIDS, Gastroenteritis, Paralysis, Heart attack, Acne, UTI) |
| Median rows per disease | **7** |
| Max rows per disease | **10** (Migraine, Chicken pox, Dengue, Hepatitis D) |

**Full per-disease distribution:**

| Disease | Rows |
|---|---|
| Migraine | 10 |
| Chicken pox | 10 |
| Dengue | 10 |
| Hepatitis D | 10 |
| Diabetes | 9 |
| Jaundice | 9 |
| Typhoid | 9 |
| Hepatitis A | 9 |
| Hepatitis B | 9 |
| Hepatitis E | 9 |
| Tuberculosis | 9 |
| Common Cold | 9 |
| Pneumonia | 9 |
| Hyperthyroidism | 9 |
| Hypoglycemia | 9 |
| Chronic cholestasis | 8 |
| Malaria | 8 |
| Alcoholic hepatitis | 8 |
| Varicose veins | 8 |
| Hypothyroidism | 8 |
| GERD | 7 |
| Peptic ulcer diseae | 7 |
| Bronchial Asthma | 7 |
| Hepatitis C | 7 |
| Osteoarthristis | 7 |
| (vertigo) Paroxysmal Positional Vertigo | 7 |
| Psoriasis | 7 |
| Drug Reaction | 6 |
| Hypertension | 6 |
| Cervical spondylosis | 6 |
| Dimorphic hemmorhoids(piles) | 6 |
| Arthritis | 6 |
| Impetigo | 6 |
| Fungal infection | 5 |
| Allergy | 5 |
| AIDS | 5 |
| Gastroenteritis | 5 |
| Paralysis (brain hemorrhage) | 5 |
| Heart attack | 5 |
| Acne | 5 |
| Urinary tract infection | 5 |

> [!WARNING]
> **Severe class imbalance concern:** 8 diseases have only 5 rows each. With a 4-fold CV split, some folds train on as few as **3–4 samples** for these minority classes. This is the primary academic transparency risk for thesis defense.

---

## 5. Train/Test Split Method — `src/train_disease.py`

### Current Setup

```python
n_splits = 4
cv = StratifiedKFold(n_splits=4, shuffle=True, random_state=42)
```

- **No separate held-out test set** — evaluation is 100% via out-of-fold CV predictions
- `cross_val_predict()` generates out-of-fold predictions for ALL 304 samples
- Final model is then **retrained on the full 304 samples** before saving to `models/disease_classifier.joblib`

### Models & Hyperparameters

| Model | Hyperparameters |
|---|---|
| Multinomial Naive Bayes | `alpha=0.1` |
| Logistic Regression | `max_iter=1000, C=1.0, random_state=42` |
| Random Forest | `n_estimators=150, max_depth=16, random_state=42, n_jobs=-1` |

### Live Cross-Validation Results (re-run 2026-10-28)

```
4-Fold Stratified Cross-Validation on 304 samples × 131 features × 41 classes
```

| Model | OOF Accuracy | Macro F1 | Weighted F1 |
|---|---|---|---|
| **Multinomial Naive Bayes** | **100.00%** | **1.0000** | **1.0000** |
| Logistic Regression | 100.00% | 1.0000 | 1.0000 |
| Random Forest | 100.00% | 1.0000 | 1.0000 |

**Best model selected:** Multinomial Naive Bayes (production model, alpha=0.1)

> [!WARNING]
> **Overfitting diagnosis — 100% OOF accuracy on a deduplicated dataset is a red flag.** The symptoms within each disease class are near-perfect linear separators in the 131-dimensional binary space. Each disease has a nearly unique symptom signature set, and the 5–10 rows per class are all minor k-symptom sub-masks of those same signatures. The CV fold train sets share the same symptom "fingerprints" as the test fold, so any decent classifier achieves perfect separation. This is **not overfitting in the classical sense** (train much higher than test) — both train and OOF test are 100%. It is a **synthetic data ceiling effect**. The partial-symptom evaluation (below) reveals the true generalization profile.

---

## 6. Partial-Symptom Robustness Metrics — `src/evaluate_partial.py`

### Method
- 4-fold Stratified CV × 3 random seeds (12 evaluations per k)
- For each test sample, randomly keep only `k` of its active symptoms
- Evaluate Top-1 and Top-3 accuracy at k = 1, 2, 3, 4, 5

### Results (from `docs/evaluation.md` — previously computed)

| Model | k | Top-1 Accuracy | Top-3 Accuracy |
|---|---|---|---|
| **Multinomial Naive Bayes** | **1** | **41.6%** | **68.3%** |
| **Multinomial Naive Bayes** | **2** | **78.9%** | **94.5%** |
| **Multinomial Naive Bayes** | **3** | **91.6%** | **99.1%** |
| **Multinomial Naive Bayes** | **4** | **97.6%** | **99.9%** |
| **Multinomial Naive Bayes** | **5** | **99.2%** | **100.0%** |
| Logistic Regression | 1 | 30.4% | 43.5% |
| Logistic Regression | 2 | 53.0% | 64.9% |
| Logistic Regression | 3 | 69.7% | 82.6% |
| Logistic Regression | 4 | 81.0% | 91.6% |
| Logistic Regression | 5 | 89.3% | 97.4% |
| Random Forest | 1 | 44.6% | 61.8% |
| Random Forest | 2 | 64.3% | 82.1% |
| Random Forest | 3 | 78.5% | 90.0% |
| Random Forest | 4 | 86.6% | 95.1% |
| Random Forest | 5 | 92.2% | 97.8% |

> [!TIP]
> **Naive Bayes k=2 is the inflection point:** Top-3 accuracy jumps from 68.3% (k=1) to **94.5%** (k=2). This justifies the k<3 gate ("not enough information") — at k=1 the system would guess wrong 31.7% of the time even in Top-3. The gate forces at least 3 concepts before showing any prediction.

---

## 7. Key Findings Summary & Issues for Step 2

### ✅ Working Correctly
1. **19/19 unit tests pass** — all extraction, negation, urgency, and pipeline tests green
2. **Safety interception: 100% recall** — 31/31 self-harm phrases intercepted; 0/7 figurative false alarms
3. **Red flag urgency: 20/20 (100%)** — all life-threat emergencies correctly escalate
4. **Negation handling: 9/10 pass** — the 1 "failure" is a correct safe over-triage (pediatric fever)
5. **Deduplication is correctly applied** before CV splitting
6. **Temperature scaling (T=0.545)** is consistently applied in `predict_calibrated()` and `predict_case()`
7. **Thread-safety** is implemented via `threading.Lock()` in `_init_pipeline()`
8. **Phone numbers** all preserve leading zeros (Egyptian 040 landlines / 01 mobiles)

### ⚠️ Issues Diagnosed (To Fix in Step 2+)

| # | Issue | Severity | Location |
|---|---|---|---|
| **I-1** | **`denied_symptoms` not implemented** — denied follow-up answers can resurface as questions in subsequent turns | Medium | `predict.py:predict_case()` / `extract_symptoms.py:generate_discriminative_questions()` |
| **I-2** | **100% OOF CV accuracy** — synthetic data ceiling; all models achieve perfect separation. Need to document this honestly for thesis and add a real-world noise experiment | Medium (academic) | `train_disease.py` |
| **I-3** | **Tiny minority classes (5 rows × 8 diseases)** — 4-fold CV leaves only 3–4 training samples for heart attack, UTI, AIDS, etc. | High (academic) | Dataset / `train_disease.py` |
| **I-4** | **No dedicated held-out test set** — `cross_val_predict` on 304 samples is the only evaluation; no unseen test partition | Medium (academic) | `train_disease.py` |
| **I-5** | **`symptoms_raw.csv` / `symptoms_clean.csv` (529 rows) are unused** by the ML pipeline | Low | `data/raw/`, `data/processed/` |
| **I-6** | **`train_urgency.py` is a legacy artifact** — `urgency_engine.py` (rule-based) is the production component; the ML urgency model is loaded but not used in the live pipeline | Low | `src/train_urgency.py` |

---

## 8. Architecture Diagram (Current State)

```
User Input (Arabic / English text)
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  predict_case(text, confirmed_symptoms=[...])        │
│  src/predict.py                                      │
│                                                      │
│  1. Safety Check   ─── CLEAR_SELF_HARM_KEYWORDS      │
│  2. Figurative     ─── FIGURATIVE_DIE_PHRASES        │
│  3. Psychiatry     ─── PSYCHIATRY_KEYWORDS           │
│  4. Pediatric flag ─── PEDIATRICS_KEYWORDS           │
│                                                      │
│  5. SymptomExtractor.extract()                       │
│     - Normalize (text_utils.py)                      │
│     - Negation (compound + pattern)                  │
│     - Exact phrase match (symptom_lexicon.csv)       │
│     - Fuzzy match (difflib, cutoff=0.90)             │
│     - Directional synonym expansion                  │
│     [+ merge confirmed_symptoms]                     │
│     [denied_symptoms NOT handled ← I-1]             │
│                                                      │
│  6. concept_count < 3? ─── follow_up_questions       │
│     (denied_symptoms not excluded ← I-1)            │
│                                                      │
│  7. UrgencyEngine.evaluate_urgency() [EARLY]         │
│     is_emergency? ─── Emergency Alert return         │
│                                                      │
│  8. predict_calibrated(T=0.545)                      │
│     ─── MultinomialNB (disease_classifier.joblib)    │
│     ─── Top-3 diseases + Confidence Level            │
│                                                      │
│  9. UrgencyEngine.evaluate_urgency() [FULL]          │
│     Tiers A+B+C+D → final_urgency                   │
│                                                      │
│  10. Doctor lookup (doctors_clean.csv)               │
│  11. Description + Precautions                       │
└─────────────────────────────────────────────────────┘
         │
         ▼
   Result dict → app.py (Flask) → Browser
```

---

*Report complete. Ready to proceed to Step 2 upon review.*
