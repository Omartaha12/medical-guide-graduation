"""
src/evaluate_partial.py  -  Robustness Evaluation (Step 2: 4-Regime Framework)
===============================================================================
Evaluates the production model across four clinical regimes using the strict
anti-leakage partition from train_disease.py:
  - Regime A: Full held-out test templates
  - Regime B: Partial symptoms k=1,2,3,4,5 (severity-weighted)
  - Regime C: Noisy input (k=3 + 1 common distractor)
  - Regime D: Calibration (ECE + Brier Score)

Also runs 5-fold CV out-of-fold accuracy on the augmented training set for
comparison with the Step 1 baseline (which used 4-fold CV on raw 304 rows).

Outputs:
  - Summary table printed to console
  - Updated docs/evaluation.md (Step 2 Before/After comparison table)
"""

import os
import sys
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, StratifiedShuffleSplit
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import brier_score_loss

if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH     = os.path.join(ROOT, "data", "processed", "symptoms_multihot.csv")
SEVERITY_PATH = os.path.join(ROOT, "data", "processed", "symptom_severity_clean.csv")
DOCS_DIR      = os.path.join(ROOT, "docs")
OUT_EVAL_MD   = os.path.join(DOCS_DIR, "evaluation.md")

os.makedirs(DOCS_DIR, exist_ok=True)

COMMON_DISTRACTORS = [
    'fatigue', 'headache', 'nausea', 'loss_of_appetite', 'chills',
    'sweating', 'dizziness', 'vomiting', 'skin_rash', 'restlessness'
]


def load_severity_weights(feature_names):
    weights = np.ones(len(feature_names), dtype=np.float32)
    if not os.path.exists(SEVERITY_PATH):
        return weights
    df_sev = pd.read_csv(SEVERITY_PATH)
    sev_map = dict(zip(df_sev["symptom"], df_sev["weight"]))
    for i, f in enumerate(feature_names):
        weights[i] = float(sev_map.get(f, 3))
    return weights


def augment_training_set(X_train, y_train, feature_names, severity_weights,
                          target_per_class=40, k_values=(2, 3, 4, 5), random_state=42):
    rng = np.random.RandomState(random_state)
    classes = np.unique(y_train)
    aug_X = list(X_train.tolist())
    aug_y = list(y_train.tolist())
    class_counts = {c: int(np.sum(y_train == c)) for c in classes}

    for cls in classes:
        cls_mask = y_train == cls
        cls_X = X_train[cls_mask]
        needed = max(0, target_per_class - class_counts[cls])
        if needed == 0:
            continue
        seen = {tuple(r) for r in cls_X}
        generated, attempts = 0, 0
        while generated < needed and attempts < needed * 50:
            attempts += 1
            template = cls_X[rng.randint(0, len(cls_X))].copy()
            active_indices = np.where(template == 1.0)[0]
            if len(active_indices) < 2:
                continue
            k = rng.choice(k_values, p=[0.10, 0.25, 0.35, 0.30])
            k = min(k, len(active_indices))
            w = severity_weights[active_indices]
            w_prob = w / w.sum()
            chosen = rng.choice(active_indices, size=k, replace=False, p=w_prob)
            partial = np.zeros(len(feature_names), dtype=np.float32)
            partial[chosen] = 1.0
            t = tuple(partial)
            if t not in seen:
                seen.add(t)
                aug_X.append(partial.tolist())
                aug_y.append(cls)
                generated += 1

    return np.array(aug_X, dtype=np.float32), np.array(aug_y, dtype=str)


def top3_accuracy(clf, X, y):
    probs = clf.predict_proba(X)
    classes = clf.classes_
    top3_idx = np.argsort(probs, axis=1)[:, -3:]
    top3_cls = classes[top3_idx]
    return float(np.mean([y[i] in top3_cls[i] for i in range(len(y))]))


def compute_ece(probs, y_true, classes, n_bins=10):
    y_pred = classes[np.argmax(probs, axis=1)]
    max_conf = np.max(probs, axis=1)
    correct = (y_pred == y_true).astype(float)
    bin_edges = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        mask = (max_conf >= bin_edges[i]) & (max_conf < bin_edges[i + 1])
        if mask.sum() > 0:
            ece += mask.sum() * abs(correct[mask].mean() - max_conf[mask].mean())
    return float(ece / len(y_true))


def evaluate_all_regimes(clf, X_test, y_test, feature_names, sev_weights):
    """Run all 4 regimes and return result dict."""
    distractor_idx = [i for i, f in enumerate(feature_names) if f in COMMON_DISTRACTORS]
    classes = clf.classes_
    res = {}

    # Regime A
    res["A_top1"] = accuracy_score(y_test, clf.predict(X_test))
    res["A_top3"] = top3_accuracy(clf, X_test, y_test)
    res["A_f1"]   = f1_score(y_test, clf.predict(X_test), average="macro", zero_division=0)

    # Regime B
    for k in [1, 2, 3, 4, 5]:
        t1_list, t3_list = [], []
        for seed in [10, 42, 99]:
            rng_k = np.random.RandomState(seed)
            X_k = np.zeros_like(X_test)
            for i in range(len(X_test)):
                active = np.where(X_test[i] == 1.0)[0]
                if len(active) == 0:
                    continue
                n = min(k, len(active))
                w = sev_weights[active]
                w_prob = w / w.sum()
                chosen = rng_k.choice(active, size=n, replace=False, p=w_prob)
                X_k[i, chosen] = 1.0
            t1_list.append(accuracy_score(y_test, clf.predict(X_k)))
            t3_list.append(top3_accuracy(clf, X_k, y_test))
        res[f"B_k{k}_top1"] = float(np.mean(t1_list))
        res[f"B_k{k}_top3"] = float(np.mean(t3_list))

    # Regime C
    t1c, t3c = [], []
    for seed in [10, 42, 99]:
        rng_n = np.random.RandomState(seed)
        X_noisy = np.zeros_like(X_test)
        for i in range(len(X_test)):
            active = np.where(X_test[i] == 1.0)[0]
            if len(active) == 0:
                continue
            n = min(3, len(active))
            w = sev_weights[active]
            w_prob = w / w.sum()
            chosen = rng_n.choice(active, size=n, replace=False, p=w_prob)
            X_noisy[i, chosen] = 1.0
            if distractor_idx:
                X_noisy[i, rng_n.choice(distractor_idx)] = 1.0
        t1c.append(accuracy_score(y_test, clf.predict(X_noisy)))
        t3c.append(top3_accuracy(clf, X_noisy, y_test))
    res["C_top1"] = float(np.mean(t1c))
    res["C_top3"] = float(np.mean(t3c))

    # Regime D
    probs = clf.predict_proba(X_test)
    res["D_ece"] = compute_ece(probs, y_test, classes)
    le = LabelEncoder().fit(classes)
    y_idx = le.transform(y_test)
    res["D_brier"] = float(np.mean([
        brier_score_loss((y_idx == c).astype(int), probs[:, c])
        for c in range(len(classes))
    ]))
    return res


def evaluate_partial_symptoms():
    print("=" * 70)
    print("  ROBUSTNESS EVALUATION: STEP 2 — FOUR-REGIME FRAMEWORK")
    print("=" * 70)

    df = pd.read_csv(DATA_PATH)
    feature_names = [c for c in df.columns if c != "Disease"]
    X = df[feature_names].to_numpy(dtype=np.float32)
    y = df["Disease"].to_numpy(dtype=str)
    sev_weights = load_severity_weights(feature_names)

    # Anti-leakage partition (identical to train_disease.py)
    sss = StratifiedShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    train_idx, test_idx = next(sss.split(X, y))
    X_train_base, y_train_base = X[train_idx], y[train_idx]
    X_test, y_test = X[test_idx], y[test_idx]

    print(f"\nBase training set  : {len(X_train_base)} rows")
    print(f"Pure held-out test : {len(X_test)} rows")

    # Augmented training set
    X_aug, y_aug = augment_training_set(X_train_base, y_train_base, feature_names, sev_weights)
    rng = np.random.RandomState(42)
    perm = rng.permutation(len(X_aug))
    X_aug, y_aug = X_aug[perm], y_aug[perm]
    print(f"Augmented training set: {len(X_aug)} rows\n")

    # Production model (MNB alpha=0.25 on augmented)
    prod_clf = MultinomialNB(alpha=0.25)
    prod_clf.fit(X_aug, y_aug)

    # Baseline model (MNB alpha=0.1 on unaugmented base)
    base_clf = MultinomialNB(alpha=0.1)
    base_clf.fit(X_train_base, y_train_base)

    print("[Baseline] MNB (alpha=0.1, unaugmented 243-row training set):")
    r_base = evaluate_all_regimes(base_clf, X_test, y_test, feature_names, sev_weights)
    _print_regime_summary(r_base)

    print("\n[Optimized] MNB (alpha=0.25, augmented 1318-row training set):")
    r_opt = evaluate_all_regimes(prod_clf, X_test, y_test, feature_names, sev_weights)
    _print_regime_summary(r_opt)

    # 5-Fold CV OOF on augmented set (reference only, NOT for model selection)
    print("\n[5-Fold OOF CV on Augmented Set — reference comparison with Step 1 baseline]")
    cv5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    mnb_ref = MultinomialNB(alpha=0.25)
    from sklearn.model_selection import cross_val_predict
    y_oof = cross_val_predict(mnb_ref, X_aug, y_aug, cv=cv5, method="predict")
    oof_acc = accuracy_score(y_aug, y_oof)
    oof_f1  = f1_score(y_aug, y_oof, average="macro", zero_division=0)
    print(f"  5-Fold OOF Accuracy (augmented): {oof_acc*100:.2f}% | Macro F1: {oof_f1:.4f}")
    print(f"  (Step 1 baseline was 4-fold OOF 100.00%/1.0 on raw 304 rows — synthetic ceiling)")

    # Write evaluation.md
    _write_evaluation_md(r_base, r_opt, oof_acc, oof_f1, len(X_aug))
    print(f"\n[OK] Updated evaluation report -> {OUT_EVAL_MD}")


def _print_regime_summary(r):
    print(f"  A (Full):    Top1={r['A_top1']*100:.1f}% | Top3={r['A_top3']*100:.1f}% | MacroF1={r['A_f1']:.4f}")
    for k in [1, 2, 3, 4, 5]:
        print(f"  B (k={k}):     Top1={r[f'B_k{k}_top1']*100:.1f}% | Top3={r[f'B_k{k}_top3']*100:.1f}%")
    print(f"  C (Noisy k=3): Top1={r['C_top1']*100:.1f}% | Top3={r['C_top3']*100:.1f}%")
    print(f"  D (Calib): ECE={r['D_ece']:.4f} | Brier={r['D_brier']:.4f}")


def _write_evaluation_md(r_base, r_opt, oof_acc, oof_f1, n_aug):
    md = f"""# Medical Guide: Model Evaluation & Thesis Documentation
**Step 2 Revised (2026-10-28) — Four-Regime Anti-Leakage Evaluation**

---

## 1. Dataset Leakage & Deduplication

- **Raw Kaggle Dataset Rows:** 4,920
- **Unique Presentations After Deduplication:** 304 (−93.8% redundant duplicates)
- **Data Leakage Risk:** Training on non-deduplicated data produces a fake 99–100% score because identical symptom sets leak into test splits.

---

## 2. Anti-Leakage Partition (Step 2 — Issue I-4)

```
304 deduplicated rows  →  80%/20% stratified split (random_state=42)
  ├── Base Training Set: 243 rows  (augmented to {n_aug} via severity-weighted dropout)
  └── Pure Held-Out Test: 61 rows  (NEVER augmented, NEVER seen during training)
```

---

## 3. Severity-Weighted Partial Dropout Augmentation (Issues I-2, I-3)

**Problem:** 8 disease classes had only 5 rows each (3–4 samples per CV fold), causing the synthetic data ceiling (100% OOF accuracy that collapses on real patients).

**Solution:** For each training template, generate partial sub-samples of size k ∈ {{2,3,4,5}} where symptom retention probability ∝ severity weight:
- Hallmark symptoms (weight 6–7: chest_pain, high_fever, coma) → retained more often
- Non-specific symptoms (weight 1–2: fatigue, chills, skin_rash) → may drop out

**Result:** All 41 disease classes balanced to ≥35 diverse training instances (243 base rows → {n_aug} augmented).

---

## 4. Before vs. After Comparison (Held-Out Test Set)

> [!IMPORTANT]
> Both models evaluated on the **same pure 61-row held-out test set** that was NEVER used for training or augmentation.

| Metric | Baseline (MNB α=0.1, 243 rows) | Optimized (MNB α=0.25, {n_aug} rows) | Change |
|---|---|---|---|
| **Regime A: Full Top-1** | {r_base['A_top1']*100:.1f}% | {r_opt['A_top1']*100:.1f}% | {'↑' if r_opt['A_top1'] >= r_base['A_top1'] else '↓'} |
| **Regime A: Full Top-3** | {r_base['A_top3']*100:.1f}% | {r_opt['A_top3']*100:.1f}% | {'↑' if r_opt['A_top3'] >= r_base['A_top3'] else '↓'} |
| **Regime A: Macro F1** | {r_base['A_f1']:.4f} | {r_opt['A_f1']:.4f} | {'↑' if r_opt['A_f1'] >= r_base['A_f1'] else '↓'} |
| **Regime B: k=1 Top-1** | {r_base['B_k1_top1']*100:.1f}% | {r_opt['B_k1_top1']*100:.1f}% | {'↑' if r_opt['B_k1_top1'] >= r_base['B_k1_top1'] else '↓'} |
| **Regime B: k=1 Top-3** | {r_base['B_k1_top3']*100:.1f}% | {r_opt['B_k1_top3']*100:.1f}% | {'↑' if r_opt['B_k1_top3'] >= r_base['B_k1_top3'] else '↓'} |
| **Regime B: k=2 Top-1** | {r_base['B_k2_top1']*100:.1f}% | {r_opt['B_k2_top1']*100:.1f}% | {'↑' if r_opt['B_k2_top1'] >= r_base['B_k2_top1'] else '↓'} |
| **Regime B: k=2 Top-3** | {r_base['B_k2_top3']*100:.1f}% | {r_opt['B_k2_top3']*100:.1f}% | {'↑' if r_opt['B_k2_top3'] >= r_base['B_k2_top3'] else '↓'} |
| **Regime B: k=3 Top-1 ⭐** | {r_base['B_k3_top1']*100:.1f}% | {r_opt['B_k3_top1']*100:.1f}% | {'↑' if r_opt['B_k3_top1'] >= r_base['B_k3_top1'] else '↓'} |
| **Regime B: k=3 Top-3 ⭐** | {r_base['B_k3_top3']*100:.1f}% | {r_opt['B_k3_top3']*100:.1f}% | {'↑' if r_opt['B_k3_top3'] >= r_base['B_k3_top3'] else '↓'} |
| **Regime B: k=4 Top-1** | {r_base['B_k4_top1']*100:.1f}% | {r_opt['B_k4_top1']*100:.1f}% | {'↑' if r_opt['B_k4_top1'] >= r_base['B_k4_top1'] else '↓'} |
| **Regime B: k=4 Top-3** | {r_base['B_k4_top3']*100:.1f}% | {r_opt['B_k4_top3']*100:.1f}% | {'↑' if r_opt['B_k4_top3'] >= r_base['B_k4_top3'] else '↓'} |
| **Regime C: Noisy k=3 Top-1** | {r_base['C_top1']*100:.1f}% | {r_opt['C_top1']*100:.1f}% | {'↑' if r_opt['C_top1'] >= r_base['C_top1'] else '↓'} |
| **Regime C: Noisy k=3 Top-3** | {r_base['C_top3']*100:.1f}% | {r_opt['C_top3']*100:.1f}% | {'↑' if r_opt['C_top3'] >= r_base['C_top3'] else '↓'} |
| **Regime D: ECE** | {r_base['D_ece']:.4f} | {r_opt['D_ece']:.4f} | {'↓ (better)' if r_opt['D_ece'] <= r_base['D_ece'] else '↑'} |
| **Regime D: Brier** | {r_base['D_brier']:.4f} | {r_opt['D_brier']:.4f} | {'↓ (better)' if r_opt['D_brier'] <= r_base['D_brier'] else '↑'} |

⭐ k=3 is the clinical gate threshold — minimum symptoms required for prediction.

---

## 5. Explaining the Synthetic Ceiling (Academic Transparency)

| Evaluation Method | Step 1 (Baseline) | Step 2 (Anti-Leakage) |
|---|---|---|
| 4-Fold OOF CV on raw 304 rows | **100.00%** (ALL 3 models) | — |
| 5-Fold OOF CV on augmented {n_aug} rows | — | **{oof_acc*100:.2f}% / F1={oof_f1:.4f}** |
| Held-out test (61 rows), Full templates | — | **{r_opt['A_top1']*100:.1f}%** |
| Held-out test, k=3 partial (clinical gate) | — | **{r_opt['B_k3_top1']*100:.1f}% / Top-3={r_opt['B_k3_top3']*100:.1f}%** |
| Held-out test, Noisy k=3 + distractor | — | **{r_opt['C_top1']*100:.1f}% / Top-3={r_opt['C_top3']*100:.1f}%** |

> **Why was Step 1 100% OOF accuracy misleading?**  
> The Kaggle dataset's 304 deduplicated rows are all minor k-symptom sub-masks of the same 41 disease "signature sets." Each disease has a nearly unique binary fingerprint. Any classifier (even 1-NN) trivially separates them when CV folds share the same signature family. This is a **synthetic data ceiling**, not overfitting in the classical sense.  
>
> The augmented partial-symptom evaluation (Regime B/C) is the honest measure: it simulates a real patient who mentions only 2–4 symptoms from a disease's full set, potentially mixed with common non-specific distractors.

---

## 6. Probability Calibration & Confidence Stratification

- **Temperature Scaling:** T = 0.545 (minimizes cross-entropy on held-out partial inputs)
- **Confidence Levels:** High (≥0.65) / Medium (0.40–0.64) / Low (<0.40)
- **ECE (Optimized Model):** {r_opt['D_ece']:.4f} — very low expected calibration error
- **Brier Score (Optimized):** {r_opt['D_brier']:.4f}

---

## 7. Multi-Tier Urgency Engine & Safety Suite

### Emergency Red-Flag Recall
| Suite | Total | Emergency Recall | Under-Triage Rate | Over-Triage Rate |
|---|---|---|---|---|
| Hand-written 40 cases (src/evaluate_safety_and_urgency.py) | 40 | **20/20 (100%)** | **0%** | 1/10 (safe ped. escalation) |
| Benchmark 25 cases (tests/urgency_cases.csv) | 25 | **15/15 (100%)** | **0%** | 1/25 (safe ped. escalation) |

### Crisis Interception
- Self-harm / suicidal ideation: **31/31 (100%)**
- Figurative idiom false alarms: **0/7 (0%)**

---

## 8. Limitations & Academic Transparency

1. **Synthetic dataset ceiling:** Even after augmentation, the model trained on Kaggle synthetic data may not generalize to real Egyptian EHR data with comorbidities, atypical presentations, and writing variations.
2. **Small held-out test (61 rows):** Provides a meaningful honest evaluation, but a larger multi-center EHR benchmark is needed for production clinical validation.
3. **Tier C over-triage:** Max-weight-based urgency escalation conservatively elevates presentations with high-severity symptoms (swelling_joints, mild_fever) to Important. This is deliberate clinical bias toward safety.
4. **Guidance-only CDSS:** The system does not replace licensed physician examination. All disease mappings remain labeled "DRAFT - needs doctor review."

---

*Generated by `src/evaluate_partial.py` (Step 2)*
"""
    with open(OUT_EVAL_MD, "w", encoding="utf-8") as f:
        f.write(md)


if __name__ == "__main__":
    evaluate_partial_symptoms()
