"""
scripts/integrate_external_clinical_data.py
=========================================
Integrates external open-source clinical symptom-disease datasets onto the existing
55 canonical diseases (data/processed/disease_map.csv) and 141 canonical symptom
columns (data/processed/symptoms_expanded_dataset.csv), with strict schema mapping,
low-information filtering (< 2 symptoms), per-disease class capping, and exact
feature-vector deduplication.

Sources integrated:
  1. Existing Baseline Dataset (data/processed/symptoms_expanded_dataset.csv)
  2. DDXPlus (aai530-group6/ddxplus — validate.csv + release_evidences.json)
  3. Extensive Clean Clinical Dataset (dhivyeshrk/Disease-Symptom-Extensive-Clean)
  4. HuggingFace Symptom-to-Disease Narrative Dataset (dux-tecblic/symptom-disease-dataset)

Note: Does NOT alter disease_map.csv or add unmapped diseases.
"""

import os
import sys
import ast
import json
import re
from collections import defaultdict
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if os.path.join(ROOT, "src") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "src"))

from src.split_anti_leakage import create_leakage_free_splits

PROCESSED_DIR = os.path.join(ROOT, "data", "processed")
EXTERNAL_DIR = os.path.join(ROOT, "data", "raw", "external")

DISEASE_MAP_PATH = os.path.join(PROCESSED_DIR, "disease_map.csv")
EXISTING_DATASET_PATH = os.path.join(PROCESSED_DIR, "symptoms_expanded_dataset.csv")
BASELINE_BACKUP_PATH = os.path.join(PROCESSED_DIR, "symptoms_baseline_pre_external.csv")
LEXICON_PATH = os.path.join(PROCESSED_DIR, "symptom_lexicon.csv")
PROVENANCE_PATH = os.path.join(PROCESSED_DIR, "integration_provenance.json")

MAX_EXTERNAL_PER_DISEASE_PER_SOURCE = 120


# ── 1. DISEASE ONTOLOGY MAPPERS (Strict Mapping to Existing 55 Canonical Labels) ──────────

DDXPLUS_DISEASE_MAP = {
    "GERD": "GERD",
    "HIV (initial infection)": "AIDS",
    "Anemia": "Iron Deficiency Anemia",
    "Viral pharyngitis": "Acute Tonsillitis & Pharyngitis",
    "Anaphylaxis": "Allergy",
    "Allergic sinusitis": "Acute Sinusitis",
    "Acute rhinosinusitis": "Acute Sinusitis",
    "Chronic rhinosinusitis": "Acute Sinusitis",
    "Tuberculosis": "Tuberculosis",
    "Acute otitis media": "Otitis Media",
    "Panic attack": "Anxiety & Panic Attack",
    "Bronchospasm / acute asthma exacerbation": "Bronchial Asthma",
    "Bronchitis": "Acute Bronchitis",
    "URTI": "Common Cold",
    "Influenza": "Common Cold",
    "Pneumonia": "Pneumonia",
    "Possible NSTEMI / STEMI": "Heart attack",
    "Unstable angina": "Heart attack",
    "Scombroid food poisoning": "Food Poisoning",
}

DHIVYESHRK_DISEASE_MAP = {
    "benign paroxysmal positional vertical (bppv)": "(vertigo) Paroymsal  Positional Vertigo",
    "human immunodeficiency virus infection (hiv)": "AIDS",
    "acne": "Acne",
    "alcoholic liver disease": "Alcoholic hepatitis",
    "allergy": "Allergy",
    "rheumatoid arthritis": "Arthritis",
    "reactive arthritis": "Arthritis",
    "septic arthritis": "Arthritis",
    "osteoarthritis": "Osteoarthristis",
    "asthma": "Bronchial Asthma",
    "spondylosis": "Cervical spondylosis",
    "chickenpox": "Chicken pox",
    "common cold": "Common Cold",
    "dengue fever": "Dengue",
    "diabetes": "Diabetes ",
    "hemorrhoids": "Dimorphic hemmorhoids(piles)",
    "drug reaction": "Drug Reaction",
    "fungal infection of the skin": "Fungal infection",
    "fungal infection of the hair": "Fungal infection",
    "gastroesophageal reflux disease (gerd)": "GERD",
    "infectious gastroenteritis": "Gastroenteritis",
    "noninfectious gastroenteritis": "Gastroenteritis",
    "heart attack": "Heart attack",
    "malignant hypertension": "Hypertension ",
    "graves disease": "Hyperthyroidism",
    "hypoglycemia": "Hypoglycemia",
    "hypothyroidism": "Hypothyroidism",
    "impetigo": "Impetigo",
    "malaria": "Malaria",
    "migraine": "Migraine",
    "intracerebral hemorrhage": "Paralysis (brain hemorrhage)",
    "intracranial hemorrhage": "Paralysis (brain hemorrhage)",
    "subarachnoid hemorrhage": "Paralysis (brain hemorrhage)",
    "gastroduodenal ulcer": "Peptic ulcer diseae",
    "pneumonia": "Pneumonia",
    "psoriasis": "Psoriasis",
    "tuberculosis": "Tuberculosis",
    "typhoid fever": "Typhoid",
    "urinary tract infection": "Urinary tract infection",
    "varicose veins": "Varicose veins",
    "irritable bowel syndrome": "Irritable Bowel Syndrome",
    "acute sinusitis": "Acute Sinusitis",
    "chronic sinusitis": "Acute Sinusitis",
    "tonsillitis": "Acute Tonsillitis & Pharyngitis",
    "pharyngitis": "Acute Tonsillitis & Pharyngitis",
    "anemia": "Iron Deficiency Anemia",
    "kidney stone": "Renal Colic & Kidney Stones",
    "gastritis": "Acute Gastritis",
    "acute otitis media": "Otitis Media",
    "otitis media": "Otitis Media",
    "conjunctivitis": "Conjunctivitis",
    "conjunctivitis due to bacteria": "Conjunctivitis",
    "conjunctivitis due to virus": "Conjunctivitis",
    "sciatica": "Sciatica & Lumbar Disc",
    "degenerative disc disease": "Sciatica & Lumbar Disc",
    "gout": "Gout",
    "heat exhaustion": "Heat Exhaustion",
    "panic attack": "Anxiety & Panic Attack",
    "panic disorder": "Anxiety & Panic Attack",
    "anxiety": "Anxiety & Panic Attack",
    "acute bronchitis": "Acute Bronchitis",
}


# ── 2. SYMPTOM ONTOLOGY MAPPERS (Strict Mapping to 141 Canonical Features) ──────────────

DDXPLUS_EVIDENCE_TO_SYMPTOMS = {
    "E_91": ["high_fever"],
    "E_159": ["altered_sensorium"],
    "E_39": ["altered_sensorium"],
    "E_129": ["skin_rash"],
    "E_154": ["pale_skin"],
    "E_155": ["palpitations", "fast_heart_rate"],
    "E_164": ["palpitations"],
    "E_210": ["stomach_bleeding", "vomiting"],
    "E_140": ["bloody_stool"],
    "E_179": ["bloody_stool"],
    "E_51": ["diarrhoea"],
    "E_75": ["breathlessness"],
    "E_67": ["breathlessness"],
    "E_64": ["breathlessness"],
    "E_66": ["breathlessness"],
    "E_214": ["breathlessness"],
    "E_89": ["fatigue"],
    "E_175": ["fatigue", "malaise"],
    "E_144": ["muscle_pain"],
    "E_114": ["irritability"],
    "E_82": ["dizziness"],
    "E_76": ["dizziness"],
    "E_148": ["nausea"],
    "E_211": ["vomiting"],
    "E_166": ["vomiting"],
    "E_94": ["chills", "shivering"],
    "E_161": ["loss_of_appetite"],
    "E_32": ["loss_of_appetite"],
    "E_162": ["weight_loss"],
    "E_174": ["weight_loss"],
    "E_96": ["weight_gain"],
    "E_173": ["acidity"],
    "E_201": ["cough"],
    "E_203": ["cough"],
    "E_77": ["phlegm", "mucoid_sputum"],
    "E_45": ["blood_in_sputum"],
    "E_50": ["sweating"],
    "E_97": ["sore_throat", "throat_irritation"],
    "E_9": ["swelled_lymph_nodes"],
    "E_65": ["difficulty_swallowing"],
    "E_74": ["eye_redness", "redness_of_eyes"],
    "E_170": ["watering_from_eyes"],
    "E_178": ["bruising"],
    "E_151": ["swollen_extremeties"],
    "E_188": ["dark_urine", "yellow_urine"],
    "E_182": ["runny_nose", "congestion"],
    "E_103": ["loss_of_smell"],
    "E_171": ["anxiety"],
    "E_111": ["anxiety"],
    "E_52": ["visual_disturbances"],
    "E_145": ["abnormal_menstruation"],
    "E_176": ["weakness_in_limbs"],
    "E_63": ["slurred_speech"],
    "E_192": ["stiff_neck", "neck_pain"],
}

# DDXPlus E_55 (pain location) value codes -> canonical symptom
DDXPLUS_PAIN_LOC_MAP = {
    "V_55": ["chest_pain"], "V_56": ["chest_pain"], "V_29": ["chest_pain"],
    "V_101": ["chest_pain"], "V_170": ["chest_pain"], "V_171": ["chest_pain"],
    "V_159": ["chest_pain"], "V_160": ["chest_pain"],
    "V_25": ["headache"], "V_62": ["headache"], "V_89": ["headache"],
    "V_124": ["headache"], "V_166": ["headache"], "V_167": ["headache"],
    "V_108": ["sinus_pressure"], "V_109": ["sinus_pressure"], "V_122": ["sinus_pressure"],
    "V_197": ["stomach_pain", "abdominal_pain"], "V_187": ["belly_pain", "abdominal_pain"],
    "V_87": ["abdominal_pain"], "V_88": ["abdominal_pain"],
    "V_103": ["abdominal_pain"], "V_104": ["abdominal_pain"],
    "V_14": ["abdominal_pain"], "V_15": ["abdominal_pain"],
    "V_22": ["pain_in_anal_region"],
    "V_26": ["neck_pain"], "V_38": ["neck_pain"], "V_53": ["neck_pain"], "V_54": ["neck_pain"],
    "V_39": ["back_pain"], "V_40": ["back_pain"], "V_37": ["back_pain"],
    "V_127": ["back_pain"], "V_128": ["back_pain"],
    "V_84": ["flank_pain"], "V_85": ["flank_pain"], "V_113": ["flank_pain"], "V_114": ["flank_pain"],
    "V_20": ["sore_throat"], "V_21": ["sore_throat"], "V_148": ["sore_throat"], "V_115": ["sore_throat"],
    "V_129": ["ear_pain"], "V_130": ["ear_pain"],
    "V_92": ["knee_pain"], "V_93": ["knee_pain"],
    "V_99": ["hip_joint_pain"], "V_100": ["hip_joint_pain"],
    "V_34": ["joint_pain"], "V_35": ["joint_pain"], "V_45": ["joint_pain"], "V_46": ["joint_pain"],
    "V_125": ["pain_behind_the_eyes"], "V_126": ["pain_behind_the_eyes"],
}

DHIVYESHRK_SYMPTOM_MAP = {
    "anxiety and nervousness": ["anxiety"],
    "depression": ["depression"],
    "depressive or psychotic symptoms": ["depression"],
    "shortness of breath": ["breathlessness"],
    "difficulty breathing": ["breathlessness"],
    "hurts to breath": ["breathlessness"],
    "breathing fast": ["breathlessness"],
    "sharp chest pain": ["chest_pain"],
    "chest tightness": ["chest_pain"],
    "burning chest pain": ["chest_pain", "acidity"],
    "dizziness": ["dizziness"],
    "palpitations": ["palpitations"],
    "irregular heartbeat": ["palpitations"],
    "increased heart rate": ["fast_heart_rate"],
    "sore throat": ["sore_throat"],
    "throat irritation": ["throat_irritation"],
    "swollen or red tonsils": ["sore_throat", "patches_in_throat"],
    "throat redness": ["throat_irritation"],
    "difficulty in swallowing": ["difficulty_swallowing"],
    "cough": ["cough"],
    "coughing up sputum": ["phlegm", "mucoid_sputum"],
    "pus in sputum": ["phlegm"],
    "hemoptysis": ["blood_in_sputum"],
    "nasal congestion": ["congestion"],
    "sinus congestion": ["congestion", "sinus_pressure"],
    "painful sinuses": ["sinus_pressure"],
    "coryza": ["runny_nose"],
    "sneezing": ["continuous_sneezing"],
    "blood in stool": ["bloody_stool"],
    "melena": ["bloody_stool"],
    "rectal bleeding": ["bloody_stool"],
    "flatulence": ["passage_of_gases"],
    "stomach bloating": ["bloating"],
    "jaundice": ["yellowish_skin", "yellowing_of_eyes"],
    "abusing alcohol": ["history_of_alcohol_consumption"],
    "fainting": ["altered_sensorium"],
    "delusions or hallucinations": ["altered_sensorium"],
    "disturbance of memory": ["altered_sensorium"],
    "sharp abdominal pain": ["abdominal_pain"],
    "lower abdominal pain": ["abdominal_pain"],
    "upper abdominal pain": ["abdominal_pain", "stomach_pain"],
    "burning abdominal pain": ["stomach_pain", "acidity"],
    "cramps and spasms": ["abdominal_cramps"],
    "abdominal distention": ["distention_of_abdomen"],
    "swollen abdomen": ["swelling_of_stomach"],
    "feeling ill": ["malaise"],
    "ache all over": ["malaise"],
    "vomiting": ["vomiting"],
    "vomiting blood": ["stomach_bleeding"],
    "headache": ["headache"],
    "frontal headache": ["headache"],
    "nausea": ["nausea"],
    "diarrhea": ["diarrhoea"],
    "painful urination": ["burning_micturition"],
    "frequent urination": ["polyuria", "continuous_feel_of_urine"],
    "excessive urination at night": ["polyuria"],
    "bladder discomfort": ["bladder_discomfort"],
    "unusual color or odor to urine": ["foul_smell_of_urine", "dark_urine"],
    "acne or pimples": ["pus_filled_pimples"],
    "skin rash": ["skin_rash"],
    "skin lesion": ["skin_rash"],
    "abnormal appearing skin": ["skin_rash"],
    "itching of skin": ["itching"],
    "skin dryness, peeling, scaliness, or roughness": ["skin_peeling"],
    "irregular appearing nails": ["brittle_nails"],
    "diminished vision": ["blurred_and_distorted_vision"],
    "double vision": ["visual_disturbances"],
    "eye redness": ["eye_redness", "redness_of_eyes"],
    "lacrimation": ["watering_from_eyes"],
    "itchiness of eye": ["watering_from_eyes"],
    "swollen lymph nodes": ["swelled_lymph_nodes"],
    "back pain": ["back_pain"],
    "low back pain": ["back_pain"],
    "neck pain": ["neck_pain"],
    "neck stiffness or tightness": ["stiff_neck"],
    "pain of the anus": ["pain_in_anal_region"],
    "itching of the anus": ["irritation_in_anus"],
    "restlessness": ["restlessness"],
    "ear pain": ["ear_pain"],
    "pulling at ears": ["ear_pain"],
    "fluid in ear": ["ear_pain"],
    "knee pain": ["knee_pain"],
    "knee swelling": ["swelling_joints"],
    "hip pain": ["hip_joint_pain"],
    "joint pain": ["joint_pain"],
    "joint swelling": ["swelling_joints"],
    "joint stiffness or tightness": ["movement_stiffness"],
    "weight gain": ["weight_gain"],
    "recent weight loss": ["weight_loss"],
    "underweight": ["weight_loss"],
    "heartburn": ["acidity"],
    "muscle pain": ["muscle_pain"],
    "weakness": ["muscle_weakness"],
    "muscle weakness": ["muscle_weakness"],
    "focal weakness": ["weakness_of_one_body_side"],
    "decreased heart rate": ["fast_heart_rate"],
    "decreased appetite": ["loss_of_appetite"],
    "excessive appetite": ["excessive_hunger", "increased_appetite"],
    "slurring words": ["slurred_speech"],
    "difficulty speaking": ["slurred_speech"],
    "side pain": ["flank_pain"],
    "fever": ["high_fever"],
    "feeling hot and cold": ["chills", "mild_fever"],
    "pallor": ["pale_skin"],
    "chills": ["chills"],
    "fatigue": ["fatigue"],
    "constipation": ["constipation"],
    "pallor": ["pale_skin"],
    "disturbance of smell or taste": ["loss_of_smell"],
    "sweating": ["sweating"],
    "leg swelling": ["swollen_legs"],
    "peripheral edema": ["swollen_extremeties"],
    "long menstrual periods": ["abnormal_menstruation"],
    "heavy menstrual flow": ["abnormal_menstruation"],
    "unpredictable menstruation": ["abnormal_menstruation"],
    "painful menstruation": ["abnormal_menstruation"],
    "premenstrual tension or irritability": ["irritability"],
    "emotional symptoms": ["mood_swings"],
}


def load_canonical_schema():
    df_map = pd.read_csv(DISEASE_MAP_PATH)
    canon_diseases = df_map["disease"].tolist()
    df_existing = pd.read_csv(EXISTING_DATASET_PATH)
    feature_cols = [c for c in df_existing.columns if c != "Disease"]
    return canon_diseases, feature_cols, df_existing


def extract_ddxplus_rows(feature_cols, canon_set):
    path = os.path.join(EXTERNAL_DIR, "ddxplus_validate.csv")
    if not os.path.exists(path):
        return pd.DataFrame(columns=feature_cols + ["Disease"])

    feat_idx = {f: i for i, f in enumerate(feature_cols)}
    n_feats = len(feature_cols)

    df = pd.read_csv(path, usecols=["PATHOLOGY", "EVIDENCES"])
    per_disease_seen = defaultdict(set)
    rows = []

    for pathology, ev_str in zip(df["PATHOLOGY"], df["EVIDENCES"]):
        target = DDXPLUS_DISEASE_MAP.get(str(pathology).strip())
        if not target or target not in canon_set:
            continue

        try:
            ev_list = ast.literal_eval(ev_str)
        except Exception:
            continue

        vec = np.zeros(n_feats, dtype=np.int8)
        for ev in ev_list:
            ev_s = str(ev)
            if ev_s in DDXPLUS_EVIDENCE_TO_SYMPTOMS:
                for sym in DDXPLUS_EVIDENCE_TO_SYMPTOMS[ev_s]:
                    if sym in feat_idx:
                        vec[feat_idx[sym]] = 1
            elif ev_s.startswith("E_55_@_"):
                val_code = ev_s.split("_@_", 1)[1]
                for sym in DDXPLUS_PAIN_LOC_MAP.get(val_code, []):
                    if sym in feat_idx:
                        vec[feat_idx[sym]] = 1
            elif ev_s.startswith("E_136_@_"):
                try:
                    sev = int(ev_s.split("_@_", 1)[1])
                    if sev >= 2 and "itching" in feat_idx:
                        vec[feat_idx["itching"]] = 1
                except ValueError:
                    pass

        if int(vec.sum()) < 2:
            continue

        tup = tuple(vec.tolist())
        if tup not in per_disease_seen[target]:
            per_disease_seen[target].add(tup)
            rows.append((target, int(vec.sum()), vec))

    # Cap per disease preferring symptom-rich profiles
    final_rows = []
    grouped = defaultdict(list)
    for target, cnt, vec in rows:
        grouped[target].append((cnt, vec))

    for target, items in grouped.items():
        items.sort(key=lambda x: x[0], reverse=True)
        for _, vec in items[:MAX_EXTERNAL_PER_DISEASE_PER_SOURCE]:
            row_dict = {feature_cols[i]: int(vec[i]) for i in range(n_feats)}
            row_dict["Disease"] = target
            final_rows.append(row_dict)

    return pd.DataFrame(final_rows) if final_rows else pd.DataFrame(columns=feature_cols + ["Disease"])


def extract_dhivyeshrk_rows(feature_cols, canon_set):
    path = os.path.join(EXTERNAL_DIR, "dhivyeshrk_extensive.csv")
    if not os.path.exists(path):
        return pd.DataFrame(columns=feature_cols + ["Disease"])

    header_cols = pd.read_csv(path, nrows=0).columns.tolist()
    usable_ext_cols = [c for c in header_cols if c in DHIVYESHRK_SYMPTOM_MAP]
    usecols = ["diseases"] + usable_ext_cols

    feat_idx = {f: i for i, f in enumerate(feature_cols)}
    n_feats = len(feature_cols)

    # Read in chunks to keep memory small and fast
    per_disease_seen = defaultdict(set)
    grouped = defaultdict(list)

    for chunk in pd.read_csv(path, usecols=usecols, chunksize=50000):
        mapped = chunk["diseases"].astype(str).str.strip().str.lower().map(DHIVYESHRK_DISEASE_MAP)
        mask = mapped.isin(canon_set)
        if not mask.any():
            continue
        sub = chunk.loc[mask].copy()
        mapped_sub = mapped.loc[mask]

        ext_mat = sub[usable_ext_cols].values
        targets = mapped_sub.values

        # Build projection matrix from usable_ext_cols -> 141 canonical features
        proj = np.zeros((len(usable_ext_cols), n_feats), dtype=np.int8)
        for j, ec in enumerate(usable_ext_cols):
            for canon_sym in DHIVYESHRK_SYMPTOM_MAP[ec]:
                if canon_sym in feat_idx:
                    proj[j, feat_idx[canon_sym]] = 1

        mapped_mat = (ext_mat @ proj > 0).astype(np.int8)
        counts = mapped_mat.sum(axis=1)

        for idx_row in range(len(targets)):
            if counts[idx_row] < 2:
                continue
            target = targets[idx_row]
            vec = mapped_mat[idx_row]
            tup = tuple(vec.tolist())
            if tup not in per_disease_seen[target]:
                per_disease_seen[target].add(tup)
                grouped[target].append((int(counts[idx_row]), vec))

    final_rows = []
    for target, items in grouped.items():
        items.sort(key=lambda x: x[0], reverse=True)
        for _, vec in items[:MAX_EXTERNAL_PER_DISEASE_PER_SOURCE]:
            row_dict = {feature_cols[i]: int(vec[i]) for i in range(n_feats)}
            row_dict["Disease"] = target
            final_rows.append(row_dict)

    return pd.DataFrame(final_rows) if final_rows else pd.DataFrame(columns=feature_cols + ["Disease"])


def extract_dux_text_rows(feature_cols, canon_diseases):
    train_p = os.path.join(EXTERNAL_DIR, "dux_train.csv")
    test_p = os.path.join(EXTERNAL_DIR, "dux_test.csv")
    map_p = os.path.join(EXTERNAL_DIR, "dux_mapping.json")
    if not (os.path.exists(train_p) and os.path.exists(test_p) and os.path.exists(map_p)):
        return pd.DataFrame(columns=feature_cols + ["Disease"])

    with open(map_p, encoding="utf-8") as f:
        dux_map = json.load(f)
    inv_map = {v: k for k, v in dux_map.items()}
    canon_lower = {c.lower().strip(): c for c in canon_diseases}

    df_dux = pd.concat([pd.read_csv(train_p), pd.read_csv(test_p)], ignore_index=True)
    df_dux["ext_name"] = df_dux["label"].map(inv_map).astype(str).str.lower().str.strip()
    df_dux["Disease"] = df_dux["ext_name"].map(canon_lower)
    df_dux = df_dux[df_dux["Disease"].notna()].copy()

    # Build comprehensive English phrase lookup from symptom_lexicon + canonical names + medical aliases
    phrase_to_sym = defaultdict(set)
    for f in feature_cols:
        clean_f = f.replace("_", " ").lower().strip()
        phrase_to_sym[clean_f].add(f)

    if os.path.exists(LEXICON_PATH):
        lex = pd.read_csv(LEXICON_PATH)
        for _, r in lex.iterrows():
            sym = str(r["symptom"]).strip()
            phr = str(r["phrase"]).strip().lower()
            if sym in feature_cols and phr.isascii() and len(phr) >= 4:
                phrase_to_sym[phr].add(sym)

    extra_en_aliases = {
        "shortness of breath": "breathlessness",
        "difficulty breathing": "breathlessness",
        "trouble breathing": "breathlessness",
        "chest tightness": "chest_pain",
        "heartburn": "acidity",
        "acid reflux": "acidity",
        "runny nose": "runny_nose",
        "stuffy nose": "congestion",
        "nasal congestion": "congestion",
        "sore throat": "sore_throat",
        "diarrhea": "diarrhoea",
        "watery stools": "diarrhoea",
        "blurry vision": "blurred_and_distorted_vision",
        "blurred vision": "blurred_and_distorted_vision",
        "painful urination": "burning_micturition",
        "burning urination": "burning_micturition",
        "frequent urination": "polyuria",
        "itchy skin": "itching",
        "rash": "skin_rash",
        "stomach ache": "stomach_pain",
        "abdominal pain": "abdominal_pain",
        "tiredness": "fatigue",
        "exhaustion": "fatigue",
        "swollen joints": "swelling_joints",
        "lightheadedness": "dizziness",
        "lightheaded": "dizziness",
        "throwing up": "vomiting",
        "high temperature": "high_fever",
        "fever": "high_fever",
        "chills": "chills",
        "sneezing": "continuous_sneezing",
        "sweating": "sweating",
    }
    for k, v in extra_en_aliases.items():
        if v in feature_cols:
            phrase_to_sym[k].add(v)

    sorted_phrases = sorted(phrase_to_sym.keys(), key=len, reverse=True)
    pattern = re.compile(r"\b(" + "|".join(re.escape(p) for p in sorted_phrases) + r")\b", re.IGNORECASE)

    feat_idx = {f: i for i, f in enumerate(feature_cols)}
    n_feats = len(feature_cols)

    per_disease_seen = defaultdict(set)
    grouped = defaultdict(list)

    for text, target in zip(df_dux["text"], df_dux["Disease"]):
        txt = str(text).lower()
        # Simple English negation guard: skip phrase if preceded by 'no ' / 'without ' / 'not '
        matches = pattern.finditer(txt)
        vec = np.zeros(n_feats, dtype=np.int8)
        for m in matches:
            start = max(0, m.start() - 18)
            prefix = txt[start:m.start()]
            if re.search(r'\b(no|not|without|never|denies|negative for)\s+$', prefix):
                continue
            phr = m.group(1).lower()
            for sym in phrase_to_sym[phr]:
                if sym in feat_idx:
                    vec[feat_idx[sym]] = 1

        if int(vec.sum()) < 2:
            continue
        tup = tuple(vec.tolist())
        if tup not in per_disease_seen[target]:
            per_disease_seen[target].add(tup)
            grouped[target].append((int(vec.sum()), vec))

    final_rows = []
    for target, items in grouped.items():
        items.sort(key=lambda x: x[0], reverse=True)
        for _, vec in items[:MAX_EXTERNAL_PER_DISEASE_PER_SOURCE]:
            row_dict = {feature_cols[i]: int(vec[i]) for i in range(n_feats)}
            row_dict["Disease"] = target
            final_rows.append(row_dict)

    return pd.DataFrame(final_rows) if final_rows else pd.DataFrame(columns=feature_cols + ["Disease"])


def integrate():
    print("=" * 75)
    print("  STEP 1: EXTERNAL CLINICAL DATA SCHEMA & ONTOLOGY INTEGRATION")
    print("=" * 75)

    canon_diseases, feature_cols, df_existing = load_canonical_schema()
    canon_set = set(canon_diseases)

    # Preserve clean pre-external baseline copy on first run so audits are strictly reproducible
    if not os.path.exists(BASELINE_BACKUP_PATH):
        df_existing.to_csv(BASELINE_BACKUP_PATH, index=False, encoding="utf-8")
        print(f"Saved pre-external baseline snapshot to {BASELINE_BACKUP_PATH}")
    else:
        df_existing = pd.read_csv(BASELINE_BACKUP_PATH)

    df_base = df_existing.copy()
    df_base = df_base[df_base["Disease"].isin(canon_set)].copy()
    df_base["__source__"] = "existing_baseline"

    print(f"Loaded Baseline: {len(df_base)} rows ({df_base.drop_duplicates(subset=feature_cols).shape[0]} unique) across {df_base['Disease'].nunique()} diseases")

    print("\n[1/3] Mapping DDXPlus (aai530-group6/ddxplus)...")
    df_ddx = extract_ddxplus_rows(feature_cols, canon_set)
    df_ddx["__source__"] = "ddxplus"
    print(f"  -> Candidate unique mapped rows from DDXPlus: {len(df_ddx)} across {df_ddx['Disease'].nunique() if len(df_ddx) else 0} diseases")

    print("[2/3] Mapping Extensive Clean Clinical Dataset (dhivyeshrk)...")
    df_ext = extract_dhivyeshrk_rows(feature_cols, canon_set)
    df_ext["__source__"] = "dhivyeshrk_extensive"
    print(f"  -> Candidate unique mapped rows from Extensive Clean: {len(df_ext)} across {df_ext['Disease'].nunique() if len(df_ext) else 0} diseases")

    print("[3/3] Mapping HuggingFace Symptom Narratives (dux-tecblic)...")
    df_dux = extract_dux_text_rows(feature_cols, canon_diseases)
    df_dux["__source__"] = "dux_symptom_text"
    print(f"  -> Candidate unique mapped rows from Dux Narratives: {len(df_dux)} across {df_dux['Disease'].nunique() if len(df_dux) else 0} diseases")

    # Combine prioritizing existing_baseline -> ddxplus -> dhivyeshrk_extensive -> dux_symptom_text
    combined = pd.concat([df_base, df_ddx, df_ext, df_dux], ignore_index=True)

    # Filter out low-information rows (< 2 mapped symptoms)
    sym_counts = combined[feature_cols].sum(axis=1)
    combined = combined[sym_counts >= 2].copy()

    # Deduplicate exact feature vectors globally across dataset (ensures 0% collision & leakage)
    deduped = combined.drop_duplicates(subset=feature_cols, keep="first").reset_index(drop=True)

    # Record provenance statistics before dropping __source__
    source_counts = deduped["__source__"].value_counts().to_dict()
    per_disease_source = {}
    for d in sorted(canon_diseases):
        sub_d = deduped[deduped["Disease"] == d]
        vc = sub_d["__source__"].value_counts().to_dict()
        per_disease_source[d] = {
            "total": int(len(sub_d)),
            "existing_baseline": int(vc.get("existing_baseline", 0)),
            "ddxplus": int(vc.get("ddxplus", 0)),
            "dhivyeshrk_extensive": int(vc.get("dhivyeshrk_extensive", 0)),
            "dux_symptom_text": int(vc.get("dux_symptom_text", 0)),
        }

    with open(PROVENANCE_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "source_counts": {k: int(v) for k, v in source_counts.items()},
            "total_unique_rows": int(len(deduped)),
            "per_disease_source": per_disease_source
        }, f, indent=2)

    # Save clean integrated dataset (exact 142 columns: 141 features + Disease)
    df_final = deduped[feature_cols + ["Disease"]].copy()
    df_final.to_csv(EXISTING_DATASET_PATH, index=False, encoding="utf-8")

    print("\n" + "=" * 75)
    print(f"✅ Integrated & Deduplicated Dataset Saved: {EXISTING_DATASET_PATH}")
    print(f"   Total Unique Rows: {len(df_final)} across {df_final['Disease'].nunique()} diseases")
    print("   Breakdown by Source:")
    for src, cnt in source_counts.items():
        print(f"     - {src:<24}: {cnt} unique rows")
    print("=" * 75 + "\n")

    # Regenerate strict GroupShuffleSplit train/test splits (80/20, 0% overlap)
    create_leakage_free_splits(test_size=0.20, random_state=42)


if __name__ == "__main__":
    integrate()
