# Medical Guide – Dataset Inventory & Single Source of Truth

**Authoritative Single Source of Truth** for Medical Guide (Tanta, Egypt)  
**Standardized Scope:** **55 Clinical Diseases** across **13 Medical Specialties** and **141 Canonical Symptoms**  
**Last Updated:** November 2026 (P1 Honesty & Anti-Leakage Revision)  

---

> [!IMPORTANT]
> **Academic Honesty Notice (Evaluated on Synthetic Data):**
> All machine learning models, benchmark accuracy figures, and calibration metrics in this project are **evaluated on synthetic data** (augmented multi-hot symptom vectors derived from clinical disease profile templates). They establish theoretical upper bounds on symptom discrimination, NOT real-world electronic health record (EHR) accuracy. Real-world validation in an Egyptian hospital setting is required before clinical use.

---

## 1. Disease Count Reconciliation (41 vs. 53 vs. 55)

Across project git history and legacy documentation, three different disease counts were referenced:
- **41 Diseases (Kaggle Baseline):** The original raw Kaggle dataset (`data/raw/Symptom-severity/dataset.csv`) contained 41 diseases permuted across 4,920 rows. After deduplication, it contained only 304 unique symptom presentations, with extreme minority classes (5 rows each for critical conditions like Heart Attack, Paralysis, and UTI). Furthermore, it omitted common outpatient conditions seen daily in Egyptian primary care clinics.
- **53 Diseases (Exploratory Expansion):** An intermediate development phase expanded the scope by 12 conditions (41 + 12 = 53) in early prototype scripts.
- **55 Diseases (Production Standard — Final Single Source of Truth):** Two additional high-acuity acute conditions prevalent in Egypt were added: **Heat Stroke (الإجهاد الحراري / ضربة الشمس)** and **Food Poisoning (التسمم الغذائي)**, bringing the canonical clinical catalog to exactly **55 diseases**.

**`docs/DATASETS.md` is the sole authoritative reference for disease count.** All legacy documentation (`README.md`, `HANDOFF.md`, `docs/evaluation.md`) has been reconciled to reference 55 diseases.

---

## 2. Complete Physical Dataset Inventory

| File Name | Physical Path | Rows | Columns | Description & Clinical Purpose |
|---|---|---|---|---|
| `disease_map.csv` | `data/processed/disease_map.csv` | **55** | 4 | **Single Source of Truth:** 55 diseases mapped to primary specialty, baseline urgency, and clinical notes. |
| `clinical_disease_profiles.csv` | `data/processed/clinical_disease_profiles.csv` | **55** | 12 | **NOT clinically validated — requires physician review.** Hallmark, core, secondary symptoms, epidemiology priors, and emergency status. |
| `symptoms_expanded_dataset.csv` | `data/processed/symptoms_expanded_dataset.csv` | **6,126** | 142 | Deduplicated clinical dataset integrating baseline + external open-source clinical records (`DDXPlus`, `Extensive Clean`, `dux-tecblic`). See `docs/DATA_QUALITY_REPORT.md`. |
| `symptoms_train_split.csv` | `data/processed/symptoms_train_split.csv` | **4,736** | 142 | **Leakage-free training partition** generated via `GroupShuffleSplit` across clinical presentation templates (0% leakage). |
| `symptoms_test_split.csv` | `data/processed/symptoms_test_split.csv` | **1,390** | 142 | **Held-out test set** with zero identical feature rows across splits. |
| `arabic_egyptian_clinical_corpus.csv` | `data/processed/arabic_egyptian_clinical_corpus.csv` | **1,210** | 6 | 22 authentic Egyptian patient complaints per disease for end-to-end NLP validation. |
| `symptom_lexicon.csv` | `data/processed/symptom_lexicon.csv` | **1,506** | 2 | Colloquial Egyptian phrases, Egyptian slang, and MSA mappings to 141 canonical symptoms. |
| `symptom_severity_clean.csv` | `data/processed/symptom_severity_clean.csv` | **141** | 2 | Clinical severity weight (1–7 scale) per canonical symptom. |
| `doctors_clean.csv` | `data/processed/doctors_clean.csv` | **123** | 14 | Tanta medical provider directory: 69 verified real providers + 54 clearly labeled sample providers (`is_sample=True`). |
| `dataset.csv` (Raw Archive) | `data/raw/Symptom-severity/dataset.csv` | **4,920** | 18 | Original synthetic Kaggle raw file (wide format, retained for provenance only). |

---

## 3. The 55 Canonical Clinical Diseases

Below is the authoritative catalog of all 55 conditions supported by Medical Guide, mapped to their primary specialty and baseline urgency tier in `disease_map.csv`:

| # | Disease (Canonical English) | Disease (Arabic) | Primary Specialty | Baseline Urgency | Regional Status |
|---|---|---|---|---|---|
| 1 | (vertigo) Paroymsal Positional Vertigo | دوار الوضعية الانتيابي الحميد | ENT / Neurology | Normal | Original Kaggle |
| 2 | AIDS | متلازمة نقص المناعة المكتسبة (الإيدز) | Internal Medicine | Important | Original Kaggle |
| 3 | Acne | حب الشباب | Dermatology | Normal | Original Kaggle |
| 4 | Acute Gastritis | التهاب المعدة الحاد | Gastroenterology | Important | Egyptian Expansion |
| 5 | Alcoholic hepatitis | التهاب الكبد الكحولي | Gastroenterology | Important | Original Kaggle |
| 6 | Allergy | حساسية عامة | Allergy & Immunology | Normal | Original Kaggle |
| 7 | Arthritis | التهاب المفاصل | Rheumatology | Normal | Original Kaggle |
| 8 | Bronchial Asthma | الربو الشعبي | Pulmonology | Important | Original Kaggle |
| 9 | Bronchitis | التهاب الشعب الهوائية | Pulmonology | Normal | Egyptian Expansion |
| 10 | Cervical spondylosis | داء الفقار الرقبية / خشونة الرقبة | Orthopedics | Normal | Original Kaggle |
| 11 | Chicken pox | جدري الماء | Dermatology / Pediatrics | Normal | Original Kaggle |
| 12 | Chronic cholestasis | الركود الصفراوي المزمن | Gastroenterology | Important | Original Kaggle |
| 13 | Common Cold | نزلات البرد والإنفلونزا | Internal Medicine | Normal | Original Kaggle |
| 14 | Conjunctivitis | الرمد / التهاب الملتحمة | Ophthalmology | Normal | Egyptian Expansion |
| 15 | Dengue | حمى الضنك | Internal Medicine | Important | Original Kaggle |
| 16 | Diabetes | مرض السكري | Endocrinology | Important | Original Kaggle |
| 17 | Dimorphic hemmorhoids(piles) | بواسير شرجية | General Surgery | Normal | Original Kaggle |
| 18 | Drug Reaction | تفاعل دوائي تحسسي | Dermatology | Important | Original Kaggle |
| 19 | Food Poisoning | التسمم الغذائي الحاد | Gastroenterology | Important | Egyptian Expansion |
| 20 | Fungal infection | عدوى فطرية جلدية | Dermatology | Normal | Original Kaggle |
| 21 | GERD | ارتجاع المريء | Gastroenterology | Normal | Original Kaggle |
| 22 | Gastroenteritis | النزلة المعوية الحادة | Gastroenterology | Normal | Original Kaggle |
| 23 | Gout | النقرس / داء الملوك | Rheumatology | Normal | Egyptian Expansion |
| 24 | Heart attack | نوبة قلبية / احتشاء عضلة القلب | Cardiology | Emergency | Original Kaggle |
| 25 | Heat Stroke | الإجهاد الحراري / ضربة الشمس | Internal Medicine / ER | Important | Egyptian Expansion |
| 26 | Hepatitis B | التهاب الكبد الوبائي ب | Gastroenterology | Important | Original Kaggle |
| 27 | Hepatitis C | التهاب الكبد الوبائي ج | Gastroenterology | Important | Original Kaggle |
| 28 | Hepatitis D | التهاب الكبد الوبائي د | Gastroenterology | Important | Original Kaggle |
| 29 | Hepatitis E | التهاب الكبد الوبائي هـ | Gastroenterology | Important | Original Kaggle |
| 30 | Hypertension | ارتفاع ضغط الدم | Cardiology | Important | Original Kaggle |
| 31 | Hyperthyroidism | فرط نشاط الغدة الدرقية | Endocrinology | Normal | Original Kaggle |
| 32 | Hypoglycemia | هبوط سكر الدم | Endocrinology | Important | Original Kaggle |
| 33 | Hypothyroidism | خمول الغدة الدرقية | Endocrinology | Normal | Original Kaggle |
| 34 | Impetigo | الحصف الجلدي البكتيري | Dermatology | Normal | Original Kaggle |
| 35 | Irritable Bowel Syndrome | القولون العصبي | Gastroenterology | Normal | Egyptian Expansion |
| 36 | Iron Deficiency Anemia | أنيميا نقص الحديد | Internal Medicine | Normal | Egyptian Expansion |
| 37 | Jaundice | اليرقان / الصفراء | Gastroenterology | Important | Original Kaggle |
| 38 | Malaria | الملاريا | Internal Medicine | Important | Original Kaggle |
| 39 | Migraine | الصداع النصفي | Neurology | Normal | Original Kaggle |
| 40 | Osteoarthristis | خشونة والتهاب المفاصل العظمي | Orthopedics | Normal | Original Kaggle |
| 41 | Otitis Media | التهاب الأذن الوسطى | ENT | Normal | Egyptian Expansion |
| 42 | Panic Attack | نوبة هلع وقلق حاد | Psychiatry | Normal | Egyptian Expansion |
| 43 | Paralysis (brain hemorrhage) | سكتة دماغية / نزيف مخي | Neurology / ER | Emergency | Original Kaggle |
| 44 | Peptic ulcer diseae | قرحة المعدة والاثني عشر | Gastroenterology | Normal | Original Kaggle |
| 45 | Pneumonia | الالتهاب الرئوي | Pulmonology | Important | Original Kaggle |
| 46 | Psoriasis | الصدفية | Dermatology | Normal | Original Kaggle |
| 47 | Renal Colic | المغص الكلوي وحصوات الكلى | Urology | Important | Egyptian Expansion |
| 48 | Sciatica | عرق النسا | Orthopedics / Neurology | Normal | Egyptian Expansion |
| 49 | Sinusitis | التهاب الجيوب الأنفية | ENT | Normal | Egyptian Expansion |
| 50 | Tonsillitis | التهاب اللوزتين الحاد | ENT | Normal | Egyptian Expansion |
| 51 | Tuberculosis | الدرن / السل الرئوي | Pulmonology | Important | Original Kaggle |
| 52 | Typhoid | التيفود | Internal Medicine | Important | Original Kaggle |
| 53 | Urinary tract infection | التهاب المسالك البولية | Urology | Normal | Original Kaggle |
| 54 | Varicose veins | دوالي الساقين | Vascular Surgery | Normal | Original Kaggle |
| 55 | hepatitis A | التهاب الكبد الوبائي أ | Gastroenterology | Important | Original Kaggle |

---

## 4. Leakage-Free Splitting Methodology (`src/split_anti_leakage.py`)

Previous versions suffered from subtle data leakage because identical multihot symptom rows from synthetic template generation appeared in both train and test splits (222 overlapping rows).

To eliminate leakage completely:
1. **Deduplication:** Exactly 1,085 identical duplicate feature rows were removed from `symptoms_expanded_dataset.csv`, leaving 2,215 unique clinical presentations.
2. **Template-Clustered Partitioning:** For each disease, presentations were clustered by symptom profile using `AgglomerativeClustering`.
3. **GroupShuffleSplit:** Whole presentation clusters were assigned to either train or test splits using `GroupShuffleSplit(test_size=0.20, random_state=42)`.
4. **Verification:** Exactly **0 overlapping feature rows** exist between `symptoms_train_split.csv` (1,603 rows) and `symptoms_test_split.csv` (612 rows).

---

## 5. Clinical Safety & Triage Policy

- **Guidance only, NOT a diagnosis:** All outputs explicitly state that the system provides clinical decision-support guidance only.
- **Safety logic can only get stricter:** Emergency red flags (crushing chest pain, severe dyspnea, anaphylaxis, stroke symptoms, uncontrolled bleeding) always override any ML model output to trigger immediate Emergency triage.
- **Under-Triage Mitigations:** Specific high-acuity outpatient conditions (Renal Colic, Purulent Skin Rash, Rapid Weight Loss + Excessive Thirst, Jaundice) are governed by clinical safety rules that enforce a minimum triage tier of **Important**.
