"""
src/data_augmentation.py
========================
Clinical Hallmark-Anchored Partial-Symptom Augmentation Engine.

Guarantees:
  1. Hallmark Anchoring: High-acuity and cardinal conditions (stroke/hemorrhage,
     myocardial infarction, migraine, GERD, etc.) must NEVER have their primary
     hallmark symptoms completely dropped in partial sub-samples. This prevents
     the model from learning absurd associations like generic 'vomiting' -> 'brain bleed'
     or 'acidity alone' -> 'migraine'.
  2. Realistic Gastrointestinal Representations: Ensures GERD, peptic ulcer, and
     gastroenteritis partial presentations include hallmark complaints (acidity,
     stomach pain, indigestion) without requiring a textbook 6-symptom template.
  3. Strict Determinism: Uses reproducible random seeds.
"""

import numpy as np
import pandas as pd

# Core clinical hallmark anchors: a partial sample of these conditions must contain
# at least one of these defining hallmark features.
DISEASE_HALLMARKS = {
    "Paralysis (brain hemorrhage)": [
        "weakness_of_one_body_side",
        "altered_sensorium"
    ],
    "Heart attack": [
        "chest_pain",
        "breathlessness"
    ],
    "Migraine": [
        "headache",
        "visual_disturbances"
    ],
    "GERD": [
        "acidity",
        "stomach_pain"
    ],
    "Peptic ulcer diseae": [
        "stomach_pain",
        "indigestion",
        "abdominal_pain"
    ],
    "Gastroenteritis": [
        "diarrhoea",
        "vomiting"
    ],
    "Bronchial Asthma": [
        "breathlessness",
        "cough"
    ],
    "Pneumonia": [
        "cough",
        "breathlessness",
        "high_fever"
    ],
    "Hypoglycemia": [
        "sweating",
        "shivering",
        "palpitations"
    ],
    "Hypertension": [
        "headache",
        "dizziness",
        "chest_pain"
    ],
    "Common Cold": [
        "cough",
        "continuous_sneezing",
        "chills"
    ],
    "Urinary tract infection": [
        "burning_micturition",
        "bladder_discomfort"
    ],
    "Varicose veins": [
        "cramps",
        "swollen_legs",
        "prominent_veins_on_calf"
    ],
    "Arthritis": [
        "joint_pain",
        "painful_walking"
    ],
    "Osteoarthristis": [
        "joint_pain",
        "knee_pain",
        "neck_pain"
    ]
}


def augment_training_set(X_train: np.ndarray,
                         y_train: np.ndarray,
                         feature_names: list,
                         severity_weights: np.ndarray,
                         target_per_class: int = 40,
                         k_values: tuple = (2, 3, 4, 5),
                         random_state: int = 42) -> tuple:
    """
    Hallmark-Anchored, Severity-Weighted Partial-Symptom Augmentation.

    Parameters:
      - X_train: Binary multi-hot training feature matrix.
      - y_train: Disease labels.
      - feature_names: List of 131 symptom column names.
      - severity_weights: Array of clinical severity weights per feature.
      - target_per_class: Target sample count per class (default 40).
      - k_values: Presentation subset sizes to generate (2, 3, 4, 5).
      - random_state: Random state for deterministic reproduction.

    Returns:
      (X_aug, y_aug) tuple of augmented feature matrix and disease labels.
    """
    rng = np.random.RandomState(random_state)
    classes = np.unique(y_train)
    aug_X, aug_y = [], []

    # Always include the original full templates
    aug_X.extend(X_train.tolist())
    aug_y.extend(y_train.tolist())

    class_counts = {c: int(np.sum(y_train == c)) for c in classes}
    feature_to_idx = {f: i for i, f in enumerate(feature_names)}

    acidity_idx = feature_to_idx.get("acidity")
    indigestion_idx = feature_to_idx.get("indigestion")
    stomach_pain_idx = feature_to_idx.get("stomach_pain")

    for cls in classes:
        cls_mask = (y_train == cls)
        cls_X = X_train[cls_mask]
        current_count = class_counts[cls]
        needed = max(0, target_per_class - current_count)

        if needed == 0:
            continue

        generated = 0
        attempts = 0
        seen = set()
        for template in cls_X:
            seen.add(tuple(template))

        hallmarks = DISEASE_HALLMARKS.get(cls, [])
        hallmark_indices = [feature_to_idx[h] for h in hallmarks if h in feature_to_idx]

        while generated < needed and attempts < needed * 60:
            attempts += 1
            template_idx = rng.randint(0, len(cls_X))
            template = cls_X[template_idx].copy()

            active_indices = np.where(template == 1.0)[0]
            if len(active_indices) < 2:
                continue

            # Clinical enhancement for GERD: allow realistic co-occurrence with indigestion/stomach pain
            if cls == "GERD" and acidity_idx is not None and indigestion_idx is not None:
                if rng.rand() < 0.35 and indigestion_idx not in active_indices:
                    active_indices = np.append(active_indices, indigestion_idx)

            # Choose k size: bias towards realistic 2 to 4 symptom presentations
            k = int(rng.choice(k_values, p=[0.20, 0.35, 0.30, 0.15]))
            k = min(k, len(active_indices))

            chosen = []

            # Hallmark Anchoring: Ensure at least one defining hallmark is present
            available_hallmarks = [idx for idx in hallmark_indices if idx in active_indices]
            if available_hallmarks:
                mandatory_hallmark = rng.choice(available_hallmarks)
                chosen.append(mandatory_hallmark)

            # Pick remaining (k - len(chosen)) symptoms weighted by severity
            remaining_active = [idx for idx in active_indices if idx not in chosen]
            needed_remaining = k - len(chosen)

            if needed_remaining > 0 and len(remaining_active) > 0:
                needed_remaining = min(needed_remaining, len(remaining_active))
                w = severity_weights[remaining_active]
                total_w = w.sum()
                if total_w > 0:
                    w_prob = w / total_w
                    additional = rng.choice(remaining_active, size=needed_remaining, replace=False, p=w_prob)
                    chosen.extend(additional)
                else:
                    additional = rng.choice(remaining_active, size=needed_remaining, replace=False)
                    chosen.extend(additional)

            # Build binary partial vector
            partial = np.zeros(len(feature_names), dtype=np.float32)
            partial[chosen] = 1.0

            t = tuple(partial)
            if t not in seen:
                seen.add(t)
                aug_X.append(partial.tolist())
                aug_y.append(cls)
                generated += 1

    return np.array(aug_X, dtype=np.float32), np.array(aug_y, dtype=str)
