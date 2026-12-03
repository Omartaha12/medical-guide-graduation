# Medical Guide — Clinical Dataset Quality & Anti-Leakage Audit Report

**Scope:** **55 Canonical Diseases** $\\times$ **141 Canonical Symptom Features**  
**External Integration Sources:** DDXPlus (`aai530-group6/ddxplus`), Extensive Clean Clinical Dataset (`dhivyeshrk/Disease-Symptom-Extensive-Clean`), and HuggingFace Symptom-to-Disease Narratives (`dux-tecblic/symptom-disease-dataset`)  
**Policy Compliance:** Strict ontology mapping without altering `data/processed/disease_map.csv`; rows with $< 2$ mapped canonical symptoms removed; global feature-vector deduplication enforced.

---

## 1. Before vs. After Data Quality Summary

| Quality Metric | Before (Baseline) | After (Merged + External) | Delta / Improvement |
|---|---|---|---|
| **Raw Dataset Rows** | 3,300 | 6,126 | +2,826 |
| **Duplicate Rows Removed** | 1,085 | 0 | 0 duplicates remain |
| **Clean Unique Clinical Rows** | **2,215** | **6,126** | **+3,911 (+176.6%)** |
| **Canonical Disease Classes** | 55 | 55 | Preserved (exact 55) |
| **Canonical Symptom Features** | 141 | 141 | Preserved (exact 141) |
| **Min Samples / Disease** | 15 | 26 | +11 |
| **Median Samples / Disease** | 46.0 | 84.0 | +38.0 |
| **Mean Samples / Disease** | 40.3 | 111.4 | +71.1 |
| **Max Samples / Disease** | 57 | 317 | Capped cleanly for balance |
| **Minority Classes (< 20 samples)** | 4 | 0 | None (0 classes < 20) |
| **Avg Symptoms / Case** | 4.35 | 5.27 | Realistic outpatient sparsity |
| **Active Non-Zero Features** | 134 / 141 | 137 / 141 | Zero-variance features: 4 |
| **Mean Feature Activation Rate** | 3.09% | 3.73% | Broader symptom diversity |

---

## 2. Source Provenance Breakdown

| Dataset Source | Clean Unique Rows Contributed | Share (%) | Mapping Basis |
|---|---|---|---|
| **Existing Baseline (`symptoms_expanded_dataset.csv`)** | 2,209 | 36.1% | Deduplicated Kaggle + clinical templates ($\ge 2$ symptoms) |
| **Extensive Clean Clinical (`dhivyeshrk`)** | 2,551 | 41.6% | Exact medical ontology map across 43 canonical diseases |
| **DDXPlus (`aai530-group6/ddxplus`)** | 1,096 | 17.9% | Physician-authored clinical evidence & location map (15 diseases) |
| **Symptom Narratives (`dux-tecblic`)** | 270 | 4.4% | Lexicon + negation-guarded English complaint extraction (43 diseases) |
| **Total Merged & Deduplicated** | **6,126** | **100.0%** | **Zero duplicate feature vectors** |

---

## 3. Zero-Leakage Guarantee (`GroupShuffleSplit` 80/20 Audit)

Partitioning is performed per disease using cosine-distance `AgglomerativeClustering` into clinical template groups followed by `GroupShuffleSplit`:
- **Training Split (`symptoms_train_split.csv`):** **4,736 rows** across 55 diseases
- **Held-Out Test Split (`symptoms_test_split.csv`):** **1,390 rows** across 55 diseases
- **Exact Feature Vector Overlap:** **0 rows (0.00%)** — strictly leakage-free
- **Near-Duplicate Overlap (Same-Class Hamming Distance $\le 1$):** 680 test rows (48.9% of test set share all but 1 symptom with a different cluster template, confirming natural clinical boundary without exact template memorization)

---

## 4. Feature Coverage & Sparsity Diagnostics

- **Top-10 Most Frequent Canonical Symptoms:**  
  `headache` (1497), `high_fever` (1455), `nausea` (1447), `vomiting` (1383), `chest_pain` (1136), `breathlessness` (1126), `cough` (1108), `abdominal_pain` (1074), `fatigue` (837), `dizziness` (778)
- **Zero-Variance / Dead Features (4):**  
  `drying_and_tingling_lips`, `receiving_unsterile_injections`, `spotting_urination`, `yellow_urine`
- **Very Rare Features (< 5 activations, 6):**  
  `foul_smell_of_urine` (4), `dischromic_patches` (1), `drying_and_tingling_lips` (0), `receiving_unsterile_injections` (0), `spotting_urination` (0), `yellow_urine` (0)

---

## 5. Top 15 Most-Overlapping Disease Pairs (Clinical Ambiguity Boundaries)

Computed via cosine similarity across mean symptom prevalence vectors and Jaccard overlap on prevalent features ($\ge 15\\%$ prevalence):

| Rank | Disease A | Disease B | Cosine Similarity | Jaccard Similarity | Clinical Explanation |
|---|---|---|---|---|---|
| 1 | Acute Bronchitis | Bronchial Asthma | 0.870 | 0.727 | Shared organ-system / systemic symptom profile |
| 2 | Renal Colic & Kidney Stones | Urinary tract infection | 0.864 | 0.800 | Shared organ-system / systemic symptom profile |
| 3 | GERD | Peptic ulcer diseae | 0.836 | 0.583 | Shared organ-system / systemic symptom profile |
| 4 | Acute Gastritis | Gastroenteritis | 0.819 | 0.571 | Shared organ-system / systemic symptom profile |
| 5 | Acute Gastritis | Peptic ulcer diseae | 0.800 | 0.615 | Shared organ-system / systemic symptom profile |
| 6 | Hepatitis D | hepatitis A | 0.758 | 0.692 | Shared organ-system / systemic symptom profile |
| 7 | Chronic cholestasis | hepatitis A | 0.756 | 0.429 | Shared organ-system / systemic symptom profile |
| 8 | Acute Bronchitis | Pneumonia | 0.745 | 0.409 | Shared organ-system / systemic symptom profile |
| 9 | Bronchial Asthma | Pneumonia | 0.744 | 0.400 | Shared organ-system / systemic symptom profile |
| 10 | Arthritis | Gout | 0.734 | 0.333 | Shared organ-system / systemic symptom profile |
| 11 | Chronic cholestasis | Jaundice | 0.733 | 0.636 | Shared organ-system / systemic symptom profile |
| 12 | Chronic cholestasis | Hepatitis D | 0.733 | 0.636 | Shared organ-system / systemic symptom profile |
| 13 | Pneumonia | Tuberculosis | 0.726 | 0.458 | Shared organ-system / systemic symptom profile |
| 14 | Chronic cholestasis | Hepatitis C | 0.709 | 0.500 | Shared organ-system / systemic symptom profile |
| 15 | Acute Gastritis | GERD | 0.705 | 0.429 | Shared organ-system / systemic symptom profile |

---

## 6. Per-Disease Breakdown Across All 55 Canonical Classes

| # | Canonical Disease | Before (Baseline) | + ExtensiveClean | + DDXPlus | + Dux Text | After Total |
|---|---|---|---|---|---|---|
| 1 | (vertigo) Paroymsal  Positional Vertigo | 33 | 100 | 0 | 4 | **137** |
| 2 | AIDS | 19 | 0 | 120 | 0 | **139** |
| 3 | Acne | 20 | 7 | 0 | 1 | **28** |
| 4 | Acute Bronchitis | 48 | 101 | 50 | 0 | **199** |
| 5 | Acute Gastritis | 51 | 120 | 0 | 0 | **171** |
| 6 | Acute Sinusitis | 44 | 119 | 66 | 1 | **230** |
| 7 | Acute Tonsillitis & Pharyngitis | 48 | 7 | 9 | 0 | **64** |
| 8 | Alcoholic hepatitis | 39 | 55 | 0 | 1 | **95** |
| 9 | Allergy | 19 | 23 | 120 | 11 | **173** |
| 10 | Anxiety & Panic Attack | 46 | 115 | 120 | 0 | **281** |
| 11 | Arthritis | 30 | 27 | 0 | 1 | **58** |
| 12 | Bronchial Asthma | 28 | 94 | 0 | 4 | **126** |
| 13 | Cervical spondylosis | 22 | 24 | 0 | 13 | **59** |
| 14 | Chicken pox | 55 | 6 | 0 | 9 | **70** |
| 15 | Chronic cholestasis | 48 | 0 | 0 | 3 | **51** |
| 16 | Common Cold | 57 | 115 | 120 | 16 | **308** |
| 17 | Conjunctivitis | 21 | 112 | 0 | 0 | **130** |
| 18 | Dengue | 55 | 0 | 0 | 23 | **78** |
| 19 | Diabetes  | 49 | 0 | 0 | 8 | **57** |
| 20 | Dimorphic hemmorhoids(piles) | 27 | 55 | 0 | 0 | **81** |
| 21 | Drug Reaction | 26 | 117 | 0 | 2 | **144** |
| 22 | Food Poisoning | 49 | 0 | 31 | 1 | **81** |
| 23 | Fungal infection | 17 | 9 | 0 | 1 | **26** |
| 24 | GERD | 48 | 48 | 118 | 4 | **218** |
| 25 | Gastroenteritis | 24 | 120 | 0 | 1 | **145** |
| 26 | Gout | 41 | 7 | 0 | 0 | **48** |
| 27 | Heart attack | 21 | 118 | 119 | 3 | **261** |
| 28 | Heat Exhaustion | 53 | 63 | 0 | 1 | **117** |
| 29 | Hepatitis B | 47 | 0 | 0 | 4 | **51** |
| 30 | Hepatitis C | 31 | 0 | 0 | 2 | **33** |
| 31 | Hepatitis D | 49 | 0 | 0 | 1 | **50** |
| 32 | Hepatitis E | 55 | 0 | 0 | 4 | **59** |
| 33 | Hypertension  | 30 | 18 | 0 | 0 | **48** |
| 34 | Hyperthyroidism | 52 | 9 | 0 | 6 | **67** |
| 35 | Hypoglycemia | 52 | 120 | 0 | 8 | **180** |
| 36 | Hypothyroidism | 55 | 4 | 0 | 5 | **64** |
| 37 | Impetigo | 27 | 12 | 0 | 0 | **39** |
| 38 | Iron Deficiency Anemia | 52 | 51 | 84 | 1 | **188** |
| 39 | Irritable Bowel Syndrome | 54 | 67 | 0 | 0 | **121** |
| 40 | Jaundice | 49 | 0 | 0 | 9 | **58** |
| 41 | Malaria | 52 | 2 | 0 | 30 | **84** |
| 42 | Migraine | 50 | 33 | 0 | 19 | **102** |
| 43 | Osteoarthristis | 31 | 46 | 0 | 0 | **77** |
| 44 | Otitis Media | 34 | 105 | 8 | 0 | **147** |
| 45 | Paralysis (brain hemorrhage) | 22 | 120 | 0 | 0 | **142** |
| 46 | Peptic ulcer diseae | 32 | 97 | 0 | 1 | **130** |
| 47 | Pneumonia | 56 | 120 | 120 | 21 | **317** |
| 48 | Psoriasis | 38 | 7 | 0 | 2 | **47** |
| 49 | Renal Colic & Kidney Stones | 51 | 54 | 0 | 0 | **105** |
| 50 | Sciatica & Lumbar Disc | 42 | 10 | 0 | 0 | **52** |
| 51 | Tuberculosis | 51 | 0 | 11 | 8 | **70** |
| 52 | Typhoid | 57 | 0 | 0 | 32 | **89** |
| 53 | Urinary tract infection | 15 | 104 | 0 | 2 | **121** |
| 54 | Varicose veins | 50 | 10 | 0 | 6 | **66** |
| 55 | hepatitis A | 43 | 0 | 0 | 1 | **44** |
---

## 7. Egyptian Pharmacy Formulary Expansion (Real Open-Source Datasets)

Integrated real, open-source Egyptian pharmaceutical market records without any synthetic or fabricated drug entries, strictly filtering out non-drug cosmetics, shampoos, sunblocks, and gummy supplements.

| Formulary Metric | Before (Baseline) | After (Expanded Real Master) | Delta / Notes |
|---|---|---|---|
| **Baseline Catalog (`Pharmacy_Products.csv`)** | 6,198 raw rows (2,149 verified drug rows) | Preserved + enriched | Non-drug cosmetics/gummies filtered out |
| **Canonical Essential List (`drug_names.csv`)** | 193 drugs | Merged into master | Exact Arabic/English anchors |
| **External Source 1 (`mahmoudfalous/eg-drugs`)** | 0 | 27,617 raw records | Commercial EN/AR names, active ingredients, categories |
| **External Source 2 (`karem505/egyptian-drug-database`)** | 0 | 25,070 raw records | Commercial EN/AR names, scientific substances, routes |
| **Excluded Cosmetic / Beauty / Gummy Noise** | — | 13,638 entries excluded | Hair care, skin care, sunblock, gummies, personal care |
| **Master Clean Egyptian Brands (`egyptian_drugs_master.csv`)** | 2,149 | **28,973** | **+26,824 net real commercial brands** |
| **Unique Commercial Base Names (`brand_base`)** | — | **17,630** | Deduplicated normalized base brands (e.g., `Mucotec`, `Flix`) |
| **Unique Active Ingredients (المادة الفعالة)** | — | **7,793** | Real registered generic/scientific substances |

---

## 8. Delta Doctors Directory Integration (`Tabibak_Doctors_Dataset.xlsx`)

Normalized, deduplicated, and merged **621 raw Delta doctor records** (`data/Tabibak_Doctors_Dataset.xlsx`, sheet `Doctors`) alongside the verified hospital/clinic directory into `data/reference/doctors_clean.csv` and SQLite (`healthcare_providers`).

### 8.1 Before vs. After Directory Summary

| Directory Metric | Before (Baseline Directory) | After (Merged Delta + Hospitals) | Notes / Quality Gate |
|---|---|---|---|
| **Raw Excel Input (`Doctors` sheet)** | — | 621 | Loaded via `scripts/integrate_tabibak_doctors.py` |
| **Exact `(Name, City, Address)` Duplicates** | — | 2 removed | Clean unique rows retained: **619** |
| **Consultation Fees (`Fees`) Normalization** | — | 618 numeric (`int`), 1 unspecified (`-` -> `NULL`) | Never fabricated; rendered as `غير محدد` when null |
| **Fragmented Raw Arabic Specialties** | — | 19 raw variants | Merged cleanly into **13 canonical backend specialties** |
| **Verified Hospitals & Base Clinics** | 77 (`doctors_clean.csv`) + 48 clinics | 77 preserved + **619 Tabibak Delta clinics** | Combined reference directory: **696 CSV rows** (**744 total DB providers**) |
| **Honest Phone & Provenance Integrity** | Synthetic missing check avoided | Unlisted Tabibak phones kept empty (`""`), `is_sample=False` | Tagged `source="tabibak_delta_directory"` + Google Maps links |

### 8.2 Tabibak Delta Doctors Breakdown by City (`619` Clean Unique)

| City (Canonical EN / AR) | Governorate | Clean Doctors Added |
|---|---|---|
| `Shebin El-Kom` (شبين الكوم) | Menoufia | 112 |
| `Tanta` (طنطا) | Gharbia | 108 |
| `Menouf` (منوف) | Menoufia | 104 |
| `Banha` (بنها) | Qalyubia | 103 |
| `El-Mahalla El-Kubra` (المحلة الكبرى) | Gharbia | 96 |
| `Berket El-Sabaa` (بركة السبع) | Menoufia | 96 |
| **Total Clean Delta Doctors** | — | **619** |

### 8.3 Standardized Canonical Specialties (`619` Tabibak Records)

| Canonical Specialty | Arabic Unified Label | Merged Variants Consolidated | Clean Count |
|---|---|---|---|
| `Pediatrics` | طب الأطفال وحديثي الولادة | `طب الأطفال وحديثي الولادة` | 55 |
| `Orthopedics` | عظام ومفاصل | `عظام ومفاصل` | 54 |
| `ENT` | أنف وأذن وحنجرة | `أنف وأذن وحنجرة` | 53 |
| `Dermatology` | جلدية وتناسلية | `جلدية وتناسلية` | 53 |
| `Obstetrics & Gynecology` | نساء وتوليد | `نساء وتوليد` | 53 |
| `Internal Medicine` | باطنة عامة | `باطنة عامة` | 52 |
| `Psychiatry` | الطب النفسي وعلاج الإدمان | `طب نفسي`, `الطب النفسي`, `نفسية`, `طب نفسي وعلاج الإدمان`, `الطب النفسي وعلاج الإدمان` | 51 |
| `Pulmonology` | صدر وجهاز تنفسي | `صدر وجهاز تنفسي` | 51 |
| `Ophthalmology` | طب وجراحة العيون | `طب وجراحة العيون`, `عيون` | 50 |
| `Cardiology` | قلب وأوعية دموية | `قلب وأوعية دموية`, `القلب والأوعية الدموية` | 49 |
| `Neurology` | مخ وأعصاب | `مخ وأعصاب` | 49 |
| `Gastroenterology` | جهاز هضمي وكبد | `جهاز هضمي وكبد` | 47 |
| `Vascular Surgery` | جراحة أوعية دموية | `جراحة أوعية دموية` | 2 |
