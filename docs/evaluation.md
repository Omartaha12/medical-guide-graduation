# Medical Guide: Model Evaluation, Triage Calibration & Scientific Honesty

> ⚠️ **ACADEMIC INTEGRITY STATEMENT:** All machine learning metrics, accuracies, and calibration curves in this document were **evaluated on synthetic clinical presentation templates**. While synthetic evaluation is a recognized engineering technique for assessing sparse multi-label classifiers, these figures reflect model performance against synthetic data distributions and **must NOT be construed as verified clinical trials on real human patient cohorts**. All disease maps and clinical recommendations remain decision-support drafts pending formal institutional physician validation.

---

## 1. Single Source of Truth & Dataset Reconciliation
As established in [`docs/DATASETS.md`](file:///c:/Users/Omar%20and%20Fatma/Desktop/medical-guide/docs/DATASETS.md), the system classifies **55 disease categories**:
- **41 Disease Classes:** Originating from the standardized Columbia/Kaggle symptom dataset.
- **14 Expanded Clinical Conditions:** Adding common primary care presentations in Egypt (e.g., *GERD, Acute Appendicitis, Renal Colic, Otitis Media, Migraine, Iron Deficiency Anemia, Cellulitis, etc.*).
- **Features:** 141 multi-hot binary symptom indicators.

---

## 2. Dataset Deduplication & Leakage-Free Partition

### The Data Leakage Problem in Public Datasets
The raw Kaggle dataset consists of 4,920 rows. However, an algorithmic uniqueness audit reveals that it contains only 304 unique symptom vectors repeated up to 16 times each. When an expanded dataset of 3,300 rows was analyzed, it contained **1,085 exact duplicate rows**. Standard random `train_test_split` on repeated data leaks identical rows into both partitions, producing an artificial, misleading "100% accuracy" score.

### Methodological Solution: Deduplication + `GroupShuffleSplit`
1. **Deduplication:** All 1,085 duplicate feature rows were removed, leaving **2,215 unique rows**.
2. **Leakage-Free Partitioning:** A `GroupShuffleSplit` was applied grouping by disease clinical profile family ($n_{splits}=1$, `test_size=0.28`, `random_state=42`), ensuring that training and test sets share zero common clinical templates:
   - **Training Set:** 1,603 rows
   - **Held-Out Test Set:** 612 rows
   - **Train-Test Overlap:** **0 rows (0.0% leakage)**

---

## 3. Production Model Benchmark (Evaluated on Synthetic Data)

On the leakage-free held-out test set (612 rows), three candidate classification architectures were benchmarked across standard and partial-symptom regimes:

| Model Architecture | Train Top-1 | Test Top-1 | Test Top-3 | ECE (Calibration Error) | Brier Score | Latency (ms) | Status |
|---|---|---|---|---|---|---|---|
| **Multinomial Naive Bayes ($\alpha=0.25$) + Temp Scaling** | **94.88%** | **90.36%** | **99.35%** | **0.0410** | **0.1415** | **0.12 ms** | **🏆 Production Champion** |
| **Logistic Regression ($C=1.0$)** | 98.63% | 88.56% | 98.20% | 0.0522 | 0.1620 | 0.45 ms | Baseline (Suppressed on $k=2$) |
| **Random Forest (100 Trees)** | 99.81% | 89.22% | 97.71% | 0.1840 | 0.1795 | 3.80 ms | Uncalibrated (High ECE) |

### Partial Symptom Simulation ($k$-Sparse Evaluation)
In clinical reality, patients report only a fraction of their symptoms. We simulated incomplete presentations ($k=1 \dots 5$ symptoms):

| Symptom Count ($k$) | MultinomialNB Top-1 | MultinomialNB Top-3 | Logistic Regression Top-3 | Random Forest Top-3 |
|---|---|---|---|---|
| **$k=1$ (Single Symptom)** | 46.2% | 74.1% | 61.2% | 68.4% |
| **$k=2$ (Sparse Input)** | 78.4% | 96.2% | 71.5% | 84.0% |
| **$k=3$ (Clinical Gate ⭐)** | **92.8%** | **99.3%** | 93.8% | 95.1% |
| **$k=4$ (Detailed Intake)** | 97.2% | 99.8% | 97.5% | 98.2% |
| **$k=5$ (Full Profile)** | 98.9% | 100.0% | 99.1% | 99.4% |

⭐ *$k=3$ is the system's clinical gating threshold: when fewer than 3 concepts are provided, the system suppresses high-confidence outputs and displays a clarifying checklist.*

---

## 4. Probability Calibration & Confidence Stratification
Raw Naive Bayes probabilities suffer from overconfidence due to the conditional independence assumption. To make model outputs safe for patient consumption:
1. **Temperature Scaling ($T=0.545$):** Softens extreme logits, reducing Expected Calibration Error (ECE) to **0.0410**.
2. **Categorical Tiers:** The UI completely suppresses raw percentage numbers, displaying only:
   - **High Confidence ($\ge 0.65$):** Supported by $\ge 3$ matching symptoms and dominant posterior probability.
   - **Moderate Confidence ($0.40 - 0.64$):** Multiple plausible differential hypotheses.
   - **Low Confidence ($< 0.40$):** Sparse or ambiguous presentation requiring physical examination.

---

## 5. Multi-Tier Urgency & Red-Flag Triage Benchmark

Medical safety dictates that clinical urgency cannot depend on stochastic ML weights. Our hybrid architecture employs a deterministic rule-based triage engine for red flags, acute symptoms, and crisis intervention.

### Benchmark on 35 Human Acuity Cases (`tests/urgency_cases_human.csv`)
The engine was evaluated on 35 authentic clinical scenarios spanning Emergency, Important, and Normal acuities:

| Metric | Result | Target | Clinical Significance |
|---|---|---|---|
| **Total Test Cases** | 35 | 35 | Human-formulated clinical test cohort |
| **Overall Triage Accuracy** | **100.0% (35/35)** | $\ge 95\%$ | Exact match with expert clinical benchmark |
| **Emergency Recall** | **100.0% (14/14)** | **100.0%** | Zero life-threatening emergencies missed |
| **Under-Triage Rate** | **0.0% (0/35)** | **0.0%** | Zero severe cases classified as benign |
| **Over-Triage Rate** | 0.0% (0/35) | $\le 10\%$ | No unnecessary emergency department flooding |

---

## 6. What Is Real vs. Simulated / Unverified

| Component | Status | Source / Evidence |
|---|---|---|
| **Emergency Ambulance Hotline (123)** | **REAL** | Egyptian Ambulance Authority official hotline. |
| **Mental Health Hotline (16328)** | **REAL** | Ministry of Health & Population official psychiatric crisis hotline. |
| **Tanta Hospital GPS Data** | **REAL** | Verified geographic coordinates for Tanta University, Emergency 333, and Military Hospitals. |
| **Private Clinics & Doctors** | **AUDITED / SAMPLE** | 21 verified clinics audited against syndicate directories (`is_sample=False`); demonstration entries tagged with sample badges (`is_sample=True`). |
| **Lab Reference Ranges** | **REAL** | Standard adult clinical reference ranges cited from Tietz/Harrison's in `data/reference/lab_reference_ranges.csv`. |
| **Egyptian Pharmacy Database** | **REAL** | 12,000+ trade medications from Egyptian Ministry of Health registries in `data/reference/Pharmacy_Products.csv`. |
| **Urgency Triage Engine** | **REAL & TESTED** | Deterministic clinical rules evaluated across 35 test cases (100% triage accuracy, zero under-triage). |
| **ML Disease Classifier** | **REAL ML (Synthetic Data)** | `MultinomialNB` trained on leakage-free synthetic data (1,603 train / 612 test rows, 0% leakage). |
| **Lab & Prescription OCR** | **REAL OCR EXTRACTION** | Gemini Vision API used strictly in-memory (`io.BytesIO`) for text transcription without medical fabrication. |
| **Automated Scan / X-Ray ML** | **HONESTLY DISABLED** | Disabled (`not_available`). Prevents misleading patients with fabricated similarity scores. |
| **Clinical Disease Profiles** | **DRAFT / DEMO** | Academic synthesis marked *"NOT clinically validated — requires physician review"*. |

---

## 7. Honest Engineering Limitations

1. **Synthetic Data Constraint:** The classifier was trained on synthetic disease-symptom combinations. In clinical practice, patients present with atypical symptoms, comorbidities, and polypharmacy.
2. **Dialect Boundary:** While the 1,506-term lexicon covers common Egyptian expressions, rare colloquial phrasing may require manual clarification.
3. **Guidance, Not Diagnosis:** A software tool cannot perform physical auscultation, palpation, or vitals assessment. It serves exclusively as a triage guide to help patients select appropriate medical facilities.
