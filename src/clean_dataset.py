"""
src/clean_dataset.py  -  PHASE 1
=================================
Loads dataset.csv (Symptom-severity dataset with 41 diseases),
explains and removes duplicate rows, cleans symptom strings,
and transforms the dataset into a multi-hot binary matrix (0/1 per symptom).

Outputs:
  - data/processed/symptoms_multihot.csv
  - data/processed/symptoms_list.csv (clean list of all 131 unique symptoms)
"""

import os
import sys
import numpy as np
import pandas as pd

# Windows UTF-8 terminal encoding support
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DATASET_PATH = os.path.join(ROOT, "data", "raw", "Symptom-severity", "dataset.csv")
PROCESSED_DIR = os.path.join(ROOT, "data", "processed")
OUT_MULTIHOT_PATH = os.path.join(PROCESSED_DIR, "symptoms_multihot.csv")
OUT_SYMPTOMS_LIST = os.path.join(PROCESSED_DIR, "symptoms_list.csv")

os.makedirs(PROCESSED_DIR, exist_ok=True)


def clean_symptom_name(val: str) -> str:
    """Normalize a symptom string: strip spaces, convert to lowercase, standardize underscores."""
    if pd.isna(val):
        return ""
    val = str(val).strip().lower()
    if val in ("nan", "none", ""):
        return ""
    # Replace multiple spaces/underscores with single underscore
    val = val.replace(" ", "_")
    while "__" in val:
        val = val.replace("__", "_")
    return val.strip("_")


def clean_disease_name(val: str) -> str:
    """Strip spaces and normalize disease name."""
    if pd.isna(val):
        return ""
    return str(val).strip()


def run_phase1():
    print("=" * 65)
    print("  PHASE 1: DATA CLEANING, DEDUPLICATION & MULTI-HOT ENCODING")
    print("=" * 65)

    if not os.path.exists(RAW_DATASET_PATH):
        raise FileNotFoundError(f"Missing file: {RAW_DATASET_PATH}")

    # 1. Load raw dataset
    df_raw = pd.read_csv(RAW_DATASET_PATH)
    raw_rows = len(df_raw)
    print(f"\n[1] Loaded raw dataset: {raw_rows} rows, {df_raw.shape[1]} columns")

    # 2. Clean disease and symptom strings
    df = df_raw.copy()
    df["Disease"] = df["Disease"].apply(clean_disease_name)

    symptom_cols = [c for c in df.columns if c.startswith("Symptom")]
    for col in symptom_cols:
        df[col] = df[col].apply(clean_symptom_name)

    # 3. Collect unique symptoms per row as a sorted tuple
    def extract_symptom_set(row):
        syms = set()
        for col in symptom_cols:
            val = row[col]
            if val and val != "":
                syms.add(val)
        return tuple(sorted(syms))

    df["symptom_tuple"] = df.apply(extract_symptom_set, axis=1)

    # 4. Deduplicate (CRITICAL STEP)
    # The original dataset repeats the exact same symptom combinations ~16 times each.
    df_dedup = df.drop_duplicates(subset=["Disease", "symptom_tuple"]).copy().reset_index(drop=True)
    dedup_rows = len(df_dedup)

    print("\n" + "-" * 65)
    print("  DEDUPLICATION REPORT & DATA LEAKAGE WARNING:")
    print("-" * 65)
    print(f"  Rows BEFORE deduplication: {raw_rows}")
    print(f"  Rows AFTER  deduplication: {dedup_rows}")
    print(f"  Duplicate rows removed   : {raw_rows - dedup_rows} ({(raw_rows - dedup_rows) / raw_rows * 100:.1f}%)")
    print(f"  Total unique diseases    : {df_dedup['Disease'].nunique()}")
    print(f"  Rows per disease (range) : {df_dedup['Disease'].value_counts().min()} - {df_dedup['Disease'].value_counts().max()}")
    print("-" * 65)

    # 5. Extract all unique symptoms across the entire cleaned dataset
    all_unique_symptoms = set()
    for sym_tup in df_dedup["symptom_tuple"]:
        all_unique_symptoms.update(sym_tup)
    sorted_symptoms = sorted(all_unique_symptoms)
    print(f"\n[2] Found {len(sorted_symptoms)} unique symptoms in total.")

    # Save clean symptoms list for Phase 4 lexicon
    pd.DataFrame({"symptom": sorted_symptoms}).to_csv(OUT_SYMPTOMS_LIST, index=False)
    print(f"  -> Saved symptom list to: {OUT_SYMPTOMS_LIST}")

    # 6. Convert to Multi-Hot Binary DataFrame (0/1 for each symptom column)
    multihot_rows = []
    for _, row in df_dedup.iterrows():
        disease = row["Disease"]
        active_syms = set(row["symptom_tuple"])
        # Binary dict for all 131 symptoms
        row_dict = {"Disease": disease}
        for sym in sorted_symptoms:
            row_dict[sym] = 1 if sym in active_syms else 0
        multihot_rows.append(row_dict)

    df_multihot = pd.DataFrame(multihot_rows)
    df_multihot.to_csv(OUT_MULTIHOT_PATH, index=False)
    print(f"\n[3] Created Multi-Hot Matrix: {df_multihot.shape[0]} rows x {df_multihot.shape[1]} columns")
    print(f"  -> Target column: 'Disease' (41 classes)")
    print(f"  -> Feature columns: {len(sorted_symptoms)} binary symptom features (0 or 1)")
    print(f"  -> Saved to: {OUT_MULTIHOT_PATH}")

    # 7. Quick sample verification
    print("\n[4] Sample row preview (first 5 symptoms):")
    sample_cols = ["Disease"] + sorted_symptoms[:5]
    print(df_multihot[sample_cols].head(3).to_string(index=False))

    print("\n" + "=" * 65)
    print("  PHASE 1 COMPLETE!")
    print("=" * 65)
    return df_dedup, df_multihot, sorted_symptoms


if __name__ == "__main__":
    run_phase1()
