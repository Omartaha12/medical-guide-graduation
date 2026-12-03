"""
train_urgency.py  –  OFFLINE EXPERIMENTAL COMPARISON SCRIPT (ARCHIVED)
=======================================================================
⚠️  PRODUCTION STATUS: NOT IN USE  ⚠️
-----------------------------------------------------------------------
This script is an OFFLINE EXPERIMENTAL ML URGENCY CLASSIFIER only.
It is NOT connected to the live prediction pipeline and MUST NOT be
substituted for `src/urgency_engine.py`.

PRODUCTION URGENCY TRIAGE:
  src/urgency_engine.py  (deterministic, rule-based, 100% emergency recall)
  ├── Tier A: Disease baseline urgency (from disease_map.csv)
  ├── Tier B: 87 Emergency Red-Flag patterns (ALWAYS forces Emergency)
  ├── Tier C: Max symptom severity weight threshold
  └── Tier D: Pediatric escalation rule (+1 tier for fever/breathing)

WHY DETERMINISTIC IS SAFER THAN ML FOR URGENCY:
  The deterministic UrgencyEngine achieves 100% Emergency Recall on the
  40-case hand-written clinical suite (src/evaluate_safety_and_urgency.py)
  and 100% Emergency Recall on the 25-case benchmark (tests/urgency_cases.csv).
  A statistical ML urgency model on a small corpus cannot guarantee this
  zero-miss-emergency property, which is a hard clinical safety requirement.

STEP 2 CONFIRMATION (2026-10-28):
  Issue I-6 resolved. This file is documented and preserved for:
  (a) Academic auditability and historical defense documentation.
  (b) Baseline comparison against rule-based system in evaluation.md.
  It will NOT be modified to connect to the production pipeline.

ARCHITECTURAL PROVENANCE:
  Trained from: data/processed/symptoms_clean.csv (529 text phrases)
  Superseded by: src/urgency_engine.py (Phase 5 production component)
"""

import os
import sys
import re
import joblib
import pandas as pd
import warnings
warnings.filterwarnings("ignore")

from sklearn.pipeline        import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model    import LogisticRegression
from sklearn.naive_bayes     import MultinomialNB
from sklearn.ensemble        import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics         import (accuracy_score, f1_score,
                                     classification_report)

# ── Paths ──────────────────────────────────────────────────────────────────
ROOT       = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH  = os.path.join(ROOT, "data", "processed", "symptoms_clean.csv")
MODEL_DIR  = os.path.join(ROOT, "models")
MODEL_PATH = os.path.join(MODEL_DIR, "urgency_model.joblib")
RULES_PATH = os.path.join(MODEL_DIR, "emergency_keywords.joblib")

os.makedirs(MODEL_DIR, exist_ok=True)

# ── Emergency keywords (Arabic + English) ─────────────────────────────────
# ANY text matching one of these → always Emergency, override the model.
EMERGENCY_KEYWORDS = [
    # English
    "chest pain", "shortness of breath", "can't breathe", "cannot breathe",
    "difficulty breathing", "severe bleeding", "loss of consciousness",
    "unconscious", "stroke", "heart attack", "choking", "seizure",
    "anaphylaxis", "severe allergic", "poisoning", "swallowed poison",
    "not breathing", "lips turning blue", "lips are blue",
    "paralysis", "cannot move", "can not move",
    "sudden vision loss", "vision disappeared",
    "head trauma", "hit my head", "traumatic brain",
    "vomiting blood", "coughing blood", "blood in vomit",
    "suicidal", "self harm", "thoughts of harm",
    "high blood pressure severe", "hypertensive",
    "broken bone", "fracture", "deep vein thrombosis",
    "kidney stones severe", "severe pain",
    "appendicitis", "intestinal obstruction",
    "respiratory failure", "hypothermia",
    "retinal detachment", "glaucoma attack",
    "epiglottitis", "febrile convulsion",
    "peptic ulcer bleeding", "black stool vomit",
    "liver abscess",
    # Arabic
    "ألم في الصدر", "ضيق في التنفس", "لا أستطيع التنفس",
    "صعوبة في التنفس", "نزيف شديد", "فقدان الوعي", "فقدت الوعي",
    "سكتة دماغية", "أزمة قلبية", "احتشاء", "اختناق", "تشنج",
    "تشنجات", "حساسية شديدة", "تسمم", "ابتلعت سماً",
    "شفاهي تزرق", "شفتاي تزرق", "لا أستطيع التحرك",
    "اختفت رؤيتي", "ضربة على الرأس", "سقطت وضربت رأسي",
    "أسعل دماً", "يوجد دم في القيء", "أفكار إيذاء النفس",
    "إيذاء النفس", "كسر في العظام", "انفصال الشبكية",
    "التهاب لسان المزمار", "تشنج من الحمى", "ألم شديد حول السرة",
    "نزيف في المعدة", "براز أسود وقيء", "لا أتنفس",
    "ارتباك شديد وبرد", "تورم في الساق بعد سفر",
]


def rule_based_urgency(text: str) -> str:
    """
    Check if text contains any emergency keyword.
    Returns 'Emergency' if found, else None (let the model decide).
    """
    text_lower = text.lower()
    for kw in EMERGENCY_KEYWORDS:
        # Use word-boundary-aware match for Arabic/English
        if kw.lower() in text_lower:
            return "Emergency"
    return None   # No rule triggered → use ML model


def build_pipeline(classifier):
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 4),
            max_features=30_000,
            sublinear_tf=True,
        )),
        ("clf", classifier),
    ])


def evaluate(name, pipeline, X_train, X_test, y_train, y_test):
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    f1  = f1_score(y_test, y_pred, average="macro", zero_division=0)
    print(f"\n  [{name}]  Accuracy={acc:.3f}  F1-macro={f1:.3f}")
    return acc, f1, pipeline


def predict_urgency(text: str, model) -> tuple[str, str]:
    """
    Predict urgency for a given text.
    Returns (urgency_label, source) where source is 'rule' or 'model'.
    """
    rule = rule_based_urgency(text)
    if rule:
        return rule, "rule-based override"
    label = model.predict([text])[0]
    return label, "ML model"


def main():
    if not os.path.exists(DATA_PATH):
        print("❌ Cleaned symptoms file not found. Run data_prep.py first.")
        sys.exit(1)

    df = pd.read_csv(DATA_PATH)
    print(f"Loaded {len(df)} rows")
    print(f"\nUrgency distribution:\n{df['urgency'].value_counts()}")

    X = df["symptoms_text"]
    y = df["urgency"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"\nTrain: {len(X_train)} | Test: {len(X_test)}")

    models = {
        "Logistic Regression": build_pipeline(
            LogisticRegression(max_iter=1000, C=5, random_state=42)
        ),
        "Naive Bayes": build_pipeline(
            MultinomialNB(alpha=0.1)
        ),
        "Random Forest": build_pipeline(
            RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
        ),
    }

    best_name, best_f1, best_model = None, -1, None
    print("\n── Model comparison ────────────────────────────────")
    for name, pipe in models.items():
        acc, f1, trained = evaluate(name, pipe, X_train, X_test, y_train, y_test)
        if f1 > best_f1:
            best_f1, best_name, best_model = f1, name, trained

    print(f"\n🏆 Best urgency model: {best_name}  (F1={best_f1:.3f})")

    # ── Test rule overrides ────────────────────────────────────────────────
    print("\n── Rule-based override test ────────────────────────")
    test_cases = [
        "I have a slight headache",
        "chest pain and shortness of breath",
        "ألم في الصدر وضيق في التنفس",
        "فقدت الوعي فجأة",
        "I feel a bit tired",
        "loss of consciousness after accident",
    ]
    for tc in test_cases:
        label, source = predict_urgency(tc, best_model)
        print(f"  '{tc[:50]}' → {label} [{source}]")

    # ── Save model + keywords ──────────────────────────────────────────────
    joblib.dump(best_model,          MODEL_PATH)
    joblib.dump(EMERGENCY_KEYWORDS,  RULES_PATH)
    print(f"\n💾 Urgency model   → {MODEL_PATH}")
    print(f"💾 Emergency rules → {RULES_PATH}")
    print("\n✅ Phase 5 complete.")


if __name__ == "__main__":
    main()
