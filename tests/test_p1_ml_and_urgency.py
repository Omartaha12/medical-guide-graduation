"""
tests/test_p1_ml_and_urgency.py
===============================
Regression and integrity tests for Step 2 (P1):
  1. Leakage-Free Data Split Verification (0% leakage).
  2. Production Model Verification (MultinomialNB as sole production classifier).
  3. API Metadata Exposure (model_name == 'MultinomialNB').
  4. Fix for 3 Specific Under-Triage Scenarios (Renal Colic, Purulent Rash, Metabolic/Diabetic).
  5. Emergency Red Flag Safety Preservation (100% Emergency Recall).
  6. Negation Edge Cases (No false Emergency triggers).
  7. Human Urgency Dataset Confusion Matrix & Under-Triage Rate.
"""

import os
import sys
import pytest
import pandas as pd
import joblib
from sklearn.naive_bayes import MultinomialNB

# Ensure root & src in path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if os.path.join(ROOT, "src") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "src"))

from src.predict import predict_case
from src.urgency_engine import UrgencyEngine
from backend.app.schemas.assessment import AssessmentOut


# ── TEST SUITE 1: LEAKAGE-FREE SPLIT INTEGRITY ─────────────────────────────────

def test_leakage_free_split():
    """Verify that symptoms_train_split and symptoms_test_split have zero feature overlap."""
    train_path = os.path.join(ROOT, "data", "processed", "symptoms_train_split.csv")
    test_path = os.path.join(ROOT, "data", "processed", "symptoms_test_split.csv")

    assert os.path.exists(train_path), f"Missing train split: {train_path}"
    assert os.path.exists(test_path), f"Missing test split: {test_path}"

    df_train = pd.read_csv(train_path)
    df_test = pd.read_csv(test_path)

    feature_cols = [c for c in df_train.columns if c != "Disease"]

    train_tuples = set(tuple(x) for x in df_train[feature_cols].values)
    test_tuples = set(tuple(x) for x in df_test[feature_cols].values)

    overlap = train_tuples.intersection(test_tuples)
    assert len(overlap) == 0, f"Data leakage detected! {len(overlap)} identical rows appear in both train and test!"

    # Verify all 55 diseases exist in both splits
    assert df_train["Disease"].nunique() == 55, f"Expected 55 diseases in train, got {df_train['Disease'].nunique()}"
    assert df_test["Disease"].nunique() == 55, f"Expected 55 diseases in test, got {df_test['Disease'].nunique()}"


# ── TEST SUITE 2: PRODUCTION MODEL DECISION (MultinomialNB) ───────────────────

def test_production_model_is_multinomial_nb():
    """Verify models/disease_classifier.joblib loads MultinomialNB directly."""
    model_path = os.path.join(ROOT, "models", "disease_classifier.joblib")
    assert os.path.exists(model_path), f"Missing model artifact: {model_path}"

    model = joblib.load(model_path)
    assert isinstance(model, MultinomialNB), f"Production model must be MultinomialNB, got {type(model)}"
    assert len(model.classes_) == 55, f"Expected 55 classes, got {len(model.classes_)}"


def test_api_metadata_exposes_multinomial_nb():
    """Verify predict_case and AssessmentOut expose model_name == 'MultinomialNB'."""
    res = predict_case("صداع ودوخة وتعب عام")
    assert "model_name" in res, "model_name missing from predict_case output dictionary"
    assert res["model_name"] == "MultinomialNB", f"Expected 'MultinomialNB', got {res['model_name']}"

    # Verify AssessmentOut schema default
    assert "model_name" in AssessmentOut.model_fields, "model_name field missing from AssessmentOut schema"


# ── TEST SUITE 3: FIX FOR 3 SPECIFIC UNDER-TRIAGE SCENARIOS ────────────────────

def test_undertriage_case1_renal_colic():
    """Severe right flank pain radiating to groin must triage as Important (never Normal)."""
    # Test Arabic
    res_ar = predict_case("وجع شديد ومفاجئ في الجنب اليمين ومسمع في العانة والمغص مش بيهدى")
    assert res_ar["urgency"] in ("Important", "Emergency"), (
        f"Renal colic (AR) was under-triaged as '{res_ar['urgency']}'!"
    )

    # Test English
    res_en = predict_case("Severe right flank pain radiating to groin and lower pelvis")
    assert res_en["urgency"] in ("Important", "Emergency"), (
        f"Renal colic (EN) was under-triaged as '{res_en['urgency']}'!"
    )


def test_undertriage_case2_purulent_skin_rash():
    """Pus-filled / purulent skin rash must triage as Important (never Normal)."""
    # Test Arabic
    res_ar = predict_case("طفح جلدي منتشر ومليان صديد وبثور متقيحة وبتوجع جدا")
    assert res_ar["urgency"] in ("Important", "Emergency"), (
        f"Purulent rash (AR) was under-triaged as '{res_ar['urgency']}'!"
    )

    # Test English
    res_en = predict_case("Pus-filled purulent skin rash spreading across both arms")
    assert res_en["urgency"] in ("Important", "Emergency"), (
        f"Purulent rash (EN) was under-triaged as '{res_en['urgency']}'!"
    )


def test_undertriage_case3_metabolic_weight_loss_thirst():
    """Rapid weight loss + excessive thirst must triage as Important (never Normal)."""
    # Test Arabic
    res_ar = predict_case("نزول وزن سريع جدا وبشرب مية كتير وعطشان طول الوقت ومش بشبع")
    assert res_ar["urgency"] in ("Important", "Emergency"), (
        f"Metabolic presentation (AR) was under-triaged as '{res_ar['urgency']}'!"
    )

    # Test English
    res_en = predict_case("Rapid unexplained weight loss accompanied by excessive thirst and polyuria")
    assert res_en["urgency"] in ("Important", "Emergency"), (
        f"Metabolic presentation (EN) was under-triaged as '{res_en['urgency']}'!"
    )


# ── TEST SUITE 4: EMERGENCY SAFETY PRESERVATION ───────────────────────────────

def test_emergency_red_flags_preservation():
    """Verify acute life-threatening presentations 100% trigger Emergency."""
    emergency_cases = [
        "الم شديد وضغط كابس على صدري مع عرق بارد وتنميل في دراعي الشمال",
        "Severe crushing retrosternal chest pain radiating to left jaw and arm",
        "شفايفي وارمة ووشي منفوخ وحلقي بيقفل ومش قادر اتنفس خالص",
        "Sudden loss of consciousness fell to the floor and not responding",
        "ضعف مفاجئ في جانب كامل من جسمي ومش قادر احرك دراعي ولساني تقل",
        "صداع انفجاري مفاجئ شديد جدا اسوا صداع في حياتي كأن راسي بتنفجر",
        "Severe uncontrolled arterial bleeding from a deep wound that will not stop"
    ]
    for text in emergency_cases:
        res = predict_case(text)
        assert res["urgency"] == "Emergency", f"Emergency case failed to trigger Emergency: '{text}' (got {res['urgency']})"
        assert res["is_emergency"] is True


# ── TEST SUITE 5: NEGATION EDGE CASES ─────────────────────────────────────────

def test_negation_does_not_trigger_emergency():
    """Verify that denying red-flag symptoms does not falsely trigger Emergency."""
    negation_cases = [
        "عندي كحة ورشح بس مفيش الم في الصدر خالص ولا ضيق تنفس",
        "I have an upset stomach but absolutely no vomiting blood and no black stools",
        "صداع خفيف مع ارهاق بس بدون تشنجات وبدون فقدان للوعي",
        "I twisted my ankle walking but there is no severe bleeding and no open wound"
    ]
    for text in negation_cases:
        res = predict_case(text)
        assert res["urgency"] != "Emergency", f"Negated symptom falsely triggered Emergency: '{text}'"


# ── TEST SUITE 6: HUMAN URGENCY CASES DATASET CONFUSION MATRIX ────────────────

def test_human_urgency_cases_dataset():
    """Verify the 35 human test cases in tests/urgency_cases_human.csv achieve >=90% accuracy with 0 emergency under-triage."""
    csv_path = os.path.join(ROOT, "tests", "urgency_cases_human.csv")
    assert os.path.exists(csv_path), f"Missing human test cases: {csv_path}"

    df = pd.read_csv(csv_path)
    assert len(df) >= 30, f"Expected at least 30 human test cases, got {len(df)}"

    correct = 0
    emergency_undertriaged = 0

    for _, row in df.iterrows():
        res = predict_case(row["complaint_text"])
        pred_urg = res["urgency"]
        expected = row["expected_urgency"]

        if pred_urg == expected:
            correct += 1
        elif expected == "Emergency" and pred_urg != "Emergency":
            emergency_undertriaged += 1

    accuracy = correct / len(df)
    assert emergency_undertriaged == 0, f"Critical safety violation: {emergency_undertriaged} Emergency cases were under-triaged!"
    assert accuracy >= 0.90, f"Human cases triage accuracy ({accuracy*100:.1f}%) must be >= 90%!"
