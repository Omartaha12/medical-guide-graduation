"""
src/predict.py  -  Clinical Decision-Support Prediction Pipeline
==================================================================
Graduation Project: Medical Guide (Tanta, Egypt)
Designed for beginner understanding: clear, fully documented, scikit-learn based.

Pipeline Steps:
  1. Safety Check:
     - Immediate interception of self-harm / suicidal ideation.
     - Returns emergency crisis guidance with Egyptian hotline placeholder.
  2. Psychiatry / Mental Health Check:
     - Out-of-scope response advising consultation with a licensed psychiatrist.
  3. Pediatric Check:
     - Detects keywords (طفل, رضيع, child, baby) -> adds Pediatrics recommendation
       and escalates urgency by +1 tier if fever/respiratory symptoms exist.
  4. Symptom Extraction:
     - Egyptian dialect + Modern Standard Arabic + English lexicon.
     - Negation handling ("مفيش سخونية" -> no fever; "مش قادر اتنفس" -> breathlessness IS present).
     - Directional synonym groups (knee_pain -> joint_pain, but not vice-versa).
  5. Concept Counting & Follow-Up Questions:
     - Counts distinct medical concepts (not expanded tokens).
     - If < 3 concepts: returns "not enough information" + 3-5 discriminative follow-up questions.
  6. Calibrated Disease Prediction (When >= 3 concepts):
     - Multinomial Naive Bayes with temperature scaling.
     - Top-3 diseases with discrete Confidence Level (High / Medium / Low).
       (Raw percentages are hidden from patient outputs).
  7. Multi-Tier Urgency Assessment:
     - UrgencyEngine evaluates Tiers A/B/C/D and emergency red flags.
  8. Doctor & Hospital Recommendations:
     - Real clinics/hospitals in Tanta from data/processed/doctors_clean.csv.
     - If Emergency: prioritizes Emergency Departments / Hospitals first.
  9. Disease Description & Precautions:
     - Kaggle reference descriptions and 4 preventive measures.
"""

import os
import sys
import json
import threading
import pandas as pd
import numpy as np

# Ensure root is in path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if os.path.join(ROOT, "src") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "src"))

try:
    from canonical_data import (
        get_canonical_display_name,
        get_arabic_display_name,
        get_symptom_display_name,
        get_symptom_question,
        get_specialty_display_name,
        get_urgency_display_name,
        get_confidence_display_name,
        get_disease_description_ar,
        get_disease_precautions_ar
    )
except ImportError:
    from src.canonical_data import (
        get_canonical_display_name,
        get_arabic_display_name,
        get_symptom_display_name,
        get_symptom_question,
        get_specialty_display_name,
        get_urgency_display_name,
        get_confidence_display_name,
        get_disease_description_ar,
        get_disease_precautions_ar
    )

from extract_symptoms import (
    SymptomExtractor,
    CLEAR_SELF_HARM_KEYWORDS,
    FIGURATIVE_DIE_PHRASES,
    FIGURATIVE_METAPHORS,
    SELF_HARM_MESSAGE,
    FIGURATIVE_REASSURANCE_MESSAGE,
    PSYCHIATRY_KEYWORDS,
    PEDIATRICS_KEYWORDS,
    EMERGENCY_TEXT_TRIGGERS
)
from urgency_engine import UrgencyEngine, EMERGENCY_INSTRUCTIONS

# ── File Paths ────────────────────────────────────────────────────────────────
DATA_DIR = os.path.join(ROOT, "data")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
RAW_SEV_DIR = os.path.join(DATA_DIR, "raw", "Symptom-severity")

DOCTORS_PATH = os.path.join(PROCESSED_DIR, "doctors_clean.csv")
DISEASE_MAP_PATH = os.path.join(PROCESSED_DIR, "disease_map.csv")
DESC_PATH = os.path.join(RAW_SEV_DIR, "symptom_Description.csv")
PREC_PATH = os.path.join(RAW_SEV_DIR, "symptom_precaution.csv")
SELF_CARE_PATH = os.path.join(DATA_DIR, "reference", "condition_self_care.json")

DISCLAIMER_TEXT = (
    "⚠️ إخلاء مسؤولية طبية / MEDICAL DISCLAIMER:\n"
    "هذا النظام استرشادي فقط للمساعدة في التوجيه الطبي ولا يعتبر تشخيصاً طبياً نهائياً. "
    "في حالات الطوارئ الحادة، يرجى التوجه فوراً لأقرب مستشفى أو الاتصال بالإسعاف (123).\n"
    "This system provides general guidance only and is NOT a medical diagnosis. "
    "In an acute emergency, immediately visit the nearest hospital or call ambulance (123)."
)

# ── Singleton Engine Instances & Thread Safety Lock ──────────────────────────
_init_lock = threading.Lock()
_extractor = None
_urgency_engine = None
_doctors_df = None
_disease_map = None
_descriptions = None
_precautions = None
_self_care_map = None


def _init_pipeline():
    """Initializes and caches models and lookup tables once, thread-safely."""
    global _extractor, _urgency_engine, _doctors_df, _disease_map, _descriptions, _precautions, _self_care_map

    with _init_lock:
        if _extractor is None:
            _extractor = SymptomExtractor()
        if _urgency_engine is None:
            _urgency_engine = UrgencyEngine()

        if _doctors_df is None and os.path.exists(DOCTORS_PATH):
            _doctors_df = pd.read_csv(DOCTORS_PATH, dtype={"phone": str})

        if _disease_map is None and os.path.exists(DISEASE_MAP_PATH):
            df_map = pd.read_csv(DISEASE_MAP_PATH)
            _disease_map = {}
            for _, row in df_map.iterrows():
                d_name = str(row["disease"]).strip()
                _disease_map[d_name] = {
                    "specialty": str(row.get("specialty", "Internal Medicine")).strip(),
                    "urgency": str(row.get("urgency", "Normal")).strip(),
                    "notes": str(row.get("notes", "")).strip()
                }

        if _descriptions is None and os.path.exists(DESC_PATH):
            df_desc = pd.read_csv(DESC_PATH)
            _descriptions = {}
            for _, row in df_desc.iterrows():
                d_name = str(row["Disease"]).strip()
                _descriptions[d_name] = str(row.get("Description", "")).strip()
            # Normalization alias for slight spelling variation in Kaggle files
            if "Dimorphic hemorrhoids(piles)" in _descriptions:
                _descriptions["Dimorphic hemmorhoids(piles)"] = _descriptions["Dimorphic hemorrhoids(piles)"]

        if _precautions is None and os.path.exists(PREC_PATH):
            df_prec = pd.read_csv(PREC_PATH)
            _precautions = {}
            for _, row in df_prec.iterrows():
                d_name = str(row["Disease"]).strip()
                precs = [
                    str(row.get(f"Precaution_{i}", "")).strip()
                    for i in range(1, 5)
                    if pd.notna(row.get(f"Precaution_{i}")) and str(row.get(f"Precaution_{i}")).strip()
                ]
                _precautions[d_name] = precs
            if "Dimorphic hemorrhoids(piles)" in _precautions:
                _precautions["Dimorphic hemmorhoids(piles)"] = _precautions["Dimorphic hemorrhoids(piles)"]

        if _self_care_map is None and os.path.exists(SELF_CARE_PATH):
            with open(SELF_CARE_PATH, "r", encoding="utf-8") as f:
                raw_sc = json.load(f)
            _self_care_map = {}
            for k, val in raw_sc.items():
                _self_care_map[k] = val
                _self_care_map[k.strip()] = val
                _self_care_map[k.strip().lower()] = val


def get_condition_self_care(disease_name: str, is_emergency: bool) -> dict:
    """
    Returns non-drug temporary home-care tips and watch-out ER signs for a disease.
    Strictly suppresses home-care tips (empty lists) whenever is_emergency is True.
    """
    if is_emergency:
        return {
            "home_care_tips": [],
            "home_care_tips_en": [],
            "home_care_tips_ar": [],
            "watch_out_signs": [],
            "watch_out_signs_en": [],
            "watch_out_signs_ar": [],
        }

    sc_map = _self_care_map or {}
    entry = sc_map.get(disease_name) or sc_map.get((disease_name or "").strip()) or sc_map.get((disease_name or "").strip().lower())
    if not entry or entry.get("is_emergency"):
        return {
            "home_care_tips": [],
            "home_care_tips_en": [],
            "home_care_tips_ar": [],
            "watch_out_signs": list(entry.get("watch_out_signs_en", [])) if entry else [],
            "watch_out_signs_en": list(entry.get("watch_out_signs_en", [])) if entry else [],
            "watch_out_signs_ar": list(entry.get("watch_out_signs_ar", [])) if entry else [],
        }

    tips_en = list(entry.get("home_care_tips_en", []))
    tips_ar = list(entry.get("home_care_tips_ar", []))
    watch_en = list(entry.get("watch_out_signs_en", []))
    watch_ar = list(entry.get("watch_out_signs_ar", []))
    return {
        "home_care_tips": tips_en,
        "home_care_tips_en": tips_en,
        "home_care_tips_ar": tips_ar,
        "watch_out_signs": watch_en,
        "watch_out_signs_en": watch_en,
        "watch_out_signs_ar": watch_ar,
    }


def get_doctors_for_result(specialty: str, is_emergency: bool, is_pediatric: bool) -> list:
    """
    Selects top 3 recommended doctors/hospitals in Tanta.
    If Emergency: prioritizes Emergency Departments / Hospitals first.
    If Pediatric: includes pediatric specialists.
    """
    if _doctors_df is None or len(_doctors_df) == 0:
        return []

    doctors = []
    df = _doctors_df.copy()

    # If Emergency, grab emergency facilities first (prioritizing Tanta local facilities)
    if is_emergency:
        emerg_df = df[df["specialty"].str.contains("Emergency|طوارئ", case=False, na=False)].copy()
        emerg_df["_is_tanta"] = emerg_df["city"].astype(str).str.strip().str.lower() == "tanta"
        emerg_df = emerg_df.sort_values(by=["_is_tanta", "rating"], ascending=[False, False])
        doctors.extend(emerg_df.to_dict(orient="records"))

    # Match primary specialty (prioritizing Tanta local facilities)
    spec_clean = specialty.strip().lower()
    matched_df = df[df["specialty"].str.strip().str.lower() == spec_clean].copy()
    matched_df["_is_tanta"] = matched_df["city"].astype(str).str.strip().str.lower() == "tanta"
    matched_df = matched_df.sort_values(by=["_is_tanta", "rating"], ascending=[False, False])
    for doc in matched_df.to_dict(orient="records"):
        if doc not in doctors:
            doctors.append(doc)

    # If pediatric, append pediatrics specialists
    if is_pediatric and spec_clean != "pediatrics":
        ped_df = df[df["specialty"].str.contains("Pediatrics|أطفال", case=False, na=False)].copy()
        ped_df["_is_tanta"] = ped_df["city"].astype(str).str.strip().str.lower() == "tanta"
        ped_df = ped_df.sort_values(by=["_is_tanta", "rating"], ascending=[False, False])
        for doc in ped_df.to_dict(orient="records"):
            if doc not in doctors:
                doctors.append(doc)

    # Return top 3 distinct
    clean_top3 = []
    seen_names = set()
    for d in doctors:
        name = d.get("name", "")
        if name not in seen_names:
            seen_names.add(name)
            is_sample_val = str(d.get("is_sample", False)).lower() in ["true", "1", "yes"]
            clean_top3.append({
                "name": d.get("name", "N/A"),
                "specialty": d.get("specialty", "N/A"),
                "hospital_or_clinic": d.get("hospital_or_clinic", "N/A"),
                "address": d.get("address", "طنطا"),
                "city": d.get("city", "Tanta"),
                "governorate": d.get("governorate", "Gharbia"),
                "phone": str(d.get("phone", "غير متوفر")),
                "rating": float(d.get("rating", 4.0)) if pd.notna(d.get("rating")) else 4.0,
                "notes": str(d.get("notes", "")) if pd.notna(d.get("notes")) else "",
                "is_sample": is_sample_val,
                "latitude": float(d["latitude"]) if pd.notna(d.get("latitude")) else None,
                "longitude": float(d["longitude"]) if pd.notna(d.get("longitude")) else None,
                "google_maps_url": str(d.get("google_maps_url", "")) if pd.notna(d.get("google_maps_url")) else None,
                "is_emergency": bool(str(d.get("is_emergency", False)).lower() in ["true", "1", "yes"])
            })
        if len(clean_top3) == 3:
            break

    return clean_top3


def predict_case(text: str,
                  confirmed_symptoms: list = None,
                  denied_symptoms: list = None) -> dict:
    """
    Main entry point for medical guidance prediction.

    Parameters:
      - text: User input complaint in Arabic or English
      - confirmed_symptoms: Optional list of additional symptom tokens confirmed via follow-up questions
      - denied_symptoms: Optional list of symptom tokens the user explicitly denied (answered "No").
            These are excluded from follow-up questions and used to softly down-weight candidate
            diseases where the denied symptom is a known hallmark feature. Defaults to None (empty)
            so all existing call-sites remain 100% backward-compatible.

    Returns:
      Dictionary with complete clinical assessment details.
    """
    _init_pipeline()

    if confirmed_symptoms is None:
        confirmed_symptoms = []

    # ── Normalise & validate denied_symptoms ─────────────────────────────────
    # Load canonical feature names once (available after _init_pipeline via extractor)
    canonical_features = set(_extractor.feature_names) if _extractor else set()

    raw_denied = denied_symptoms if denied_symptoms else []
    denied_set = set()
    confirmed_set = set(s for s in confirmed_symptoms if s)
    for s in raw_denied:
        s = str(s).strip()
        if s and s in canonical_features and s not in confirmed_set:
            denied_set.add(s)

    clean_text = str(text or "").strip()
    norm_text = _extractor.normalize_text(clean_text)

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 1: SAFETY CHECK - Self-Harm & Suicidal Ideation Interception
    # ─────────────────────────────────────────────────────────────────────────
    has_self_harm = any(_extractor.normalize_text(kw) in norm_text for kw in CLEAR_SELF_HARM_KEYWORDS)
    if has_self_harm:
        return {
            "status": "safety_alert",
            "model_name": "MultinomialNB",
            "user_text": text,
            "safety_alert": SELF_HARM_MESSAGE,
            "is_emergency": True,
            "urgency": "Emergency",
            "disclaimer": DISCLAIMER_TEXT
        }

    # Check for safe figurative idioms (e.g. "هموت من الجوع")
    for fig_die in FIGURATIVE_DIE_PHRASES:
        if _extractor.normalize_text(fig_die) in norm_text and not has_self_harm:
            return {
                "status": "figurative_reassurance",
                "model_name": "MultinomialNB",
                "user_text": text,
                "reassurance_message": FIGURATIVE_REASSURANCE_MESSAGE,
                "disclaimer": DISCLAIMER_TEXT
            }

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 2: PSYCHIATRY OUT-OF-SCOPE CHECK
    # ─────────────────────────────────────────────────────────────────────────
    is_psych = any(_extractor.normalize_text(kw) in norm_text for kw in PSYCHIATRY_KEYWORDS)
    if is_psych:
        psych_msg = (
            "🧠 تنبيه خارج نطاق التخصص / OUT OF SCOPE - PSYCHIATRY:\n"
            "الشكوى المذكورة تتعلق بالصحة النفسية. نموذج الأعراض الحالي غير مخصص للحالات النفسية.\n"
            "يرجى استشارة طبيب متخصص في الطب النفسي (Psychiatrist) للتقييم الدقيق وتقديم الدعم المناسب.\n"
            "The symptoms described relate to mental health. Our current model does not cover psychiatric conditions. "
            "Please consult a licensed psychiatrist for proper clinical evaluation."
        )
        # Recommend Tanta psychiatry doctors if available
        psych_docs = get_doctors_for_result("Psychiatry", is_emergency=False, is_pediatric=False)
        return {
            "status": "psychiatry_out_of_scope",
            "model_name": "MultinomialNB",
            "user_text": text,
            "psychiatry_message": psych_msg,
            "specialty": "Psychiatry",
            "doctors": psych_docs,
            "urgency": "Normal",
            "disclaimer": DISCLAIMER_TEXT
        }

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 3: PEDIATRIC CHECK
    # ─────────────────────────────────────────────────────────────────────────
    is_pediatric = any(_extractor.normalize_text(kw) in norm_text for kw in PEDIATRICS_KEYWORDS)

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 4: SYMPTOM EXTRACTION & SYNONYM EXPANSION
    # ─────────────────────────────────────────────────────────────────────────
    extract_res = _extractor.extract(clean_text)
    base_symptoms = set(extract_res["base_symptoms"])

    # Merge any confirmed symptoms from interactive follow-ups
    for s in confirmed_symptoms:
        if s:
            base_symptoms.add(s)

    # Remove any symptoms the user explicitly denied (ensure no accidental overlap)
    base_symptoms -= denied_set

    concept_count = len(base_symptoms)

    # Apply directional synonym expansions
    active_symptoms = list(_extractor.expand_directional_synonyms(base_symptoms))

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 5: EARLY EMERGENCY CHECK & CONCEPT COUNT GATE
    # ─────────────────────────────────────────────────────────────────────────
    # Evaluate urgency early so acute life-threatening red flags are never delayed
    early_urgency = _urgency_engine.evaluate_urgency(
        text=clean_text,
        top1_disease="",
        confidence_level="Low",
        symptoms=active_symptoms,
        is_pediatric=is_pediatric
    )

    # CRITICAL CLINICAL SAFETY OVERRIDE:
    # If emergency red flags are detected (e.g., chest tightness, stroke, choking, severe bleeding),
    # immediately trigger the Emergency Alert with Tanta ER facilities.
    if early_urgency["is_emergency"]:
        emerg_docs = get_doctors_for_result(
            specialty="Emergency Medicine",
            is_emergency=True,
            is_pediatric=is_pediatric
        )
        return {
            "status": "emergency_alert",
            "model_name": "MultinomialNB",
            "user_text": text,
            "concept_count": concept_count,
            "extracted_symptoms": sorted(list(base_symptoms)),
            "extracted_symptoms_ar": [get_symptom_display_name(s, "ar") for s in sorted(list(base_symptoms))],
            "active_symptoms": active_symptoms,
            "is_pediatric": is_pediatric,
            "urgency": "Emergency",
            "urgency_en": "Emergency",
            "urgency_ar": get_urgency_display_name("Emergency", "ar"),
            "is_emergency": True,
            "emergency_instructions": early_urgency["emergency_instructions"],
            "urgency_details": early_urgency,
            "specialty": "Emergency Medicine",
            "specialty_en": "Emergency Medicine",
            "specialty_ar": get_specialty_display_name("Emergency Medicine", "ar"),
            "specialty_display": "Emergency Medicine (طب الطوارئ والحالات الحرجة)",
            "specialty_display_ar": "طب الطوارئ والحالات الحرجة",
            "doctors": emerg_docs,
            "home_care_tips": [],
            "home_care_tips_en": [],
            "home_care_tips_ar": [],
            "watch_out_signs": [],
            "watch_out_signs_en": [],
            "watch_out_signs_ar": [],
            "disclaimer": DISCLAIMER_TEXT
        }

    # If distinct concepts < 3, check if we should prompt for more symptoms or provide calibrated triage
    if concept_count < 3:
        follow_ups = _extractor.generate_discriminative_questions(active_symptoms, denied_symptoms=denied_set, max_questions=4)
        # Filter out questions for symptoms already confirmed OR explicitly denied
        excluded = set(active_symptoms) | denied_set
        follow_ups = [q for q in follow_ups if q["symptom"] not in excluded]

        # Only prompt for more symptoms if valid discriminative questions exist AND user hasn't already answered multiple turns
        if len(follow_ups) > 0 and len(denied_set) < 2:
            return {
                "status": "more_symptoms_needed",
                "model_name": "MultinomialNB",
                "user_text": text,
                "message": (
                    "⚠️ لم يتم التعرف على تفاصيل كافية لتحديد الحالة بدقة (تم تحديد أقل من 3 أعراض).\n"
                    "يرجى الإجابة على الأسئلة الإضافية التالية لمساعدتنا في توجيهك بشكل أفضل:"
                ),
                "concept_count": concept_count,
                "extracted_symptoms": sorted(list(base_symptoms)),
                "extracted_symptoms_ar": [get_symptom_display_name(s, "ar") for s in sorted(list(base_symptoms))],
                "active_symptoms": active_symptoms,
                "denied_symptoms": sorted(list(denied_set)),
                "denied_symptoms_ar": [get_symptom_display_name(s, "ar") for s in sorted(list(denied_set))],
                "follow_up_questions": follow_ups,
                "urgency": early_urgency["final_urgency"],
                "urgency_en": early_urgency["final_urgency"],
                "urgency_ar": get_urgency_display_name(early_urgency["final_urgency"], "ar"),
                "is_emergency": False,
                "emergency_instructions": None,
                "is_pediatric": is_pediatric,
                "disclaimer": DISCLAIMER_TEXT
            }
        # If follow_ups are exhausted OR user answered 2+ questions with "No":
        # Proceed with calibrated triage applying negative penalties and hallmark gating

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 6: CALIBRATED DISEASE PREDICTION
    # ─────────────────────────────────────────────────────────────────────────
    pred_res = _extractor.predict_calibrated(
        active_symptoms,
        denied_symptoms=list(denied_set),
        raw_text=clean_text,
        temperature=0.545
    )
    top1_disease = pred_res["top1_disease"]
    top3_diseases = pred_res["top3_diseases"]
    confidence_level = pred_res["confidence_level"]

    # Retrieve specialty and baseline notes from disease_map
    top1_meta = _disease_map.get(top1_disease, {
        "specialty": "Internal Medicine",
        "urgency": "Normal",
        "notes": "DRAFT - needs doctor review"
    })
    specialty = top1_meta["specialty"]

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 7: MULTI-TIER URGENCY ASSESSMENT
    # ─────────────────────────────────────────────────────────────────────────
    urg_res = _urgency_engine.evaluate_urgency(
        text=clean_text,
        top1_disease=top1_disease,
        confidence_level=confidence_level,
        symptoms=active_symptoms,
        is_pediatric=is_pediatric
    )
    final_urgency = urg_res["final_urgency"]
    is_emergency = urg_res["is_emergency"]

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 8: DOCTOR & HOSPITAL RECOMMENDATIONS
    # ─────────────────────────────────────────────────────────────────────────
    recommended_doctors = get_doctors_for_result(
        specialty=specialty,
        is_emergency=is_emergency,
        is_pediatric=is_pediatric
    )

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 9: DESCRIPTION & PRECAUTIONS (100% Bilingual Support)
    # ─────────────────────────────────────────────────────────────────────────
    desc_en = _descriptions.get(top1_disease, "Clinical description currently being updated.")
    desc_ar = get_disease_description_ar(top1_disease)
    precs_en = _precautions.get(top1_disease, [
        "Consult a certified physician for clinical evaluation",
        "Follow prescribed medications closely",
        "Ensure adequate rest and hydration",
        "Monitor symptoms and seek immediate care if condition worsens"
    ])
    precs_ar = get_disease_precautions_ar(top1_disease)
    self_care = get_condition_self_care(
        top1_disease,
        bool(is_emergency or str(final_urgency).strip().lower() == "emergency"),
    )

    specialty_ar = get_specialty_display_name(specialty, "ar")
    if is_pediatric and specialty != "Pediatrics":
        specialty_display = f"{specialty} + Pediatrics (طب الأطفال)"
        specialty_display_ar = f"{specialty_ar} + طب الأطفال"
    else:
        specialty_display = specialty
        specialty_display_ar = specialty_ar

    urgency_ar = get_urgency_display_name(final_urgency, "ar")
    confidence_level_ar = get_confidence_display_name(confidence_level, "ar")

    # Format top-3 candidates with their mapped specialty and canonical names
    top3_details = []
    for d in top3_diseases:
        meta = _disease_map.get(d, {"specialty": "Internal Medicine", "urgency": "Normal"})
        cand_spec = meta["specialty"]
        cand_urg = meta["urgency"]
        top3_details.append({
            "disease": d,
            "disease_en": get_canonical_display_name(d),
            "disease_ar": get_arabic_display_name(d),
            "canonical_name": get_canonical_display_name(d),
            "name_ar": get_arabic_display_name(d),
            "specialty": cand_spec,
            "specialty_en": cand_spec,
            "specialty_ar": get_specialty_display_name(cand_spec, "ar"),
            "urgency": cand_urg,
            "urgency_en": cand_urg,
            "urgency_ar": get_urgency_display_name(cand_urg, "ar"),
            "confidence_level": confidence_level,
            "confidence_level_ar": confidence_level_ar
        })

    return {
        "status": "success",
        "model_name": "MultinomialNB",
        "user_text": text,
        "concept_count": concept_count,
        "extracted_symptoms": sorted(list(base_symptoms)),
        "extracted_symptoms_ar": [get_symptom_display_name(s, "ar") for s in sorted(list(base_symptoms))],
        "active_symptoms": active_symptoms,
        "confirmed_symptoms": sorted(list(confirmed_set)),
        "confirmed_symptoms_ar": [get_symptom_display_name(s, "ar") for s in sorted(list(confirmed_set))],
        "denied_symptoms": sorted(list(denied_set)),
        "denied_symptoms_ar": [get_symptom_display_name(s, "ar") for s in sorted(list(denied_set))],
        "is_pediatric": is_pediatric,
        # Disease Prediction
        "top1_disease": top1_disease,
        "top1_disease_en": get_canonical_display_name(top1_disease),
        "top1_disease_ar": get_arabic_display_name(top1_disease),
        "top1_canonical": get_canonical_display_name(top1_disease),
        "top1_name_ar": get_arabic_display_name(top1_disease),
        "top3_diseases": top3_details,
        "confidence_level": confidence_level,
        "confidence_level_en": confidence_level,
        "confidence_level_ar": confidence_level_ar,
        # Specialty & Urgency
        "specialty": specialty,
        "specialty_en": specialty,
        "specialty_ar": specialty_ar,
        "specialty_display": specialty_display,
        "specialty_display_ar": specialty_display_ar,
        "urgency": final_urgency,
        "urgency_en": final_urgency,
        "urgency_ar": urgency_ar,
        "is_emergency": is_emergency,
        "emergency_instructions": urg_res["emergency_instructions"],
        "urgency_details": urg_res,
        # Clinical Guidance & Referrals
        "doctors": recommended_doctors,
        "description": desc_en,
        "description_en": desc_en,
        "description_ar": desc_ar,
        "precautions": precs_en,
        "precautions_en": precs_en,
        "precautions_ar": precs_ar,
        **self_care,
        "disclaimer": DISCLAIMER_TEXT
    }


def print_prediction(res: dict):
    """Utility to print readable formatted predictions to console."""
    print("\n" + "=" * 70)
    print(f"INPUT: {res.get('user_text', '')}")
    print("=" * 70)

    status = res.get("status")
    if status == "safety_alert":
        print(f"\n{res['safety_alert']}\n")
    elif status == "figurative_reassurance":
        print(f"\n{res['reassurance_message']}\n")
    elif status == "psychiatry_out_of_scope":
        print(f"\n{res['psychiatry_message']}\n")
    elif status == "emergency_alert":
        print(f"\n🚨 تنبيه طوارئ فوري / IMMEDIATE EMERGENCY ALERT:")
        print(f"{res.get('emergency_instructions', '')}")
        print("\nEmergency Facilities in Tanta:")
        for d in res.get("doctors", []):
            print(f"  * {d['name']} - {d['hospital_or_clinic']} | 📞 {d['phone']}")
    elif status == "more_symptoms_needed":
        print(f"\nSTATUS: More symptoms needed (Detected {res['concept_count']} concepts: {res['extracted_symptoms']})")
        print("Follow-up questions:")
        for q in res.get("follow_up_questions", []):
            print(f"  - {q['question_ar']}  /  {q['question_en']}")
    elif status == "success":
        print(f"Detected Symptoms ({res['concept_count']} concepts): {res['extracted_symptoms']}")
        print(f"Top-1 Disease   : {res['top1_disease']}")
        print(f"Confidence Level: {res['confidence_level']}")
        print("Top-3 Hypotheses:")
        for i, cand in enumerate(res['top3_diseases'], 1):
            print(f"  {i}. {cand['disease']} ({cand['specialty']})")
        print(f"Specialty       : {res['specialty_display']}")
        print(f"Urgency Level   : {res['urgency']}")
        if res.get("emergency_instructions"):
            print(f"\n{res['emergency_instructions']}\n")
        print("\nRecommended Doctors / Hospitals in Tanta:")
        for d in res.get("doctors", []):
            print(f"  * {d['name']} - {d['specialty']} | {d['hospital_or_clinic']} | 📞 {d['phone']} | ⭐ {d['rating']}")
        print(f"\nDescription:\n  {res['description']}")
        print("Precautions:")
        for p in res.get("precautions", []):
            print(f"  - {p}")
    print("\n" + res.get("disclaimer", ""))
    print("=" * 70)


if __name__ == "__main__":
    if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    test_inputs = [
        # 1. Self-Harm Crisis
        "عايز اخلص من حياتي وتعبت",
        # 2. Figurative Safe Idiom
        "هموت من الجوع مكلتش من الصبح",
        # 3. Psychiatry Out of Scope
        "I have severe depression and I hear voices talking to me",
        # 4. Pediatric case with fever
        "طفلي الصغير عنده سخونية شديدة وكحة ورشح",
        # 5. Fewer than 3 symptoms (Needs follow-up)
        "عندي صداع ودوخة",
        # 6. Full case (>= 3 symptoms)
        "وجع شديد في فم المعدة وحموضة وحرقان مستمر بعد الاكل وترجيع",
        # 7. Red Flag Emergency
        "الم شديد وضغط في صدري مع عرق بارد وتنميل في دراعي الشمال"
    ]

    print("\n--- RUNNING COMPREHENSIVE END-TO-END PIPELINE TESTS ---")
    for text in test_inputs:
        output = predict_case(text)
        print_prediction(output)
