"""
src/split_anti_leakage.py
=========================
Creates a strictly leakage-free train/test partition from data/processed/symptoms_expanded_dataset.csv:
1. Deduplicates exact duplicate feature rows.
2. Groups rows by clinical presentation template using AgglomerativeClustering on symptom profiles.
3. Uses GroupShuffleSplit per disease to ensure whole presentation templates are partitioned
   into train or test, with ZERO feature vector overlap across splits (0% leakage).
4. Saves data/processed/symptoms_train_split.csv and data/processed/symptoms_test_split.csv.
"""

import os
import sys
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.cluster import AgglomerativeClustering

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESSED_DIR = os.path.join(ROOT, "data", "processed")
EXPANDED_PATH = os.path.join(PROCESSED_DIR, "symptoms_expanded_dataset.csv")
TRAIN_PATH = os.path.join(PROCESSED_DIR, "symptoms_train_split.csv")
TEST_PATH = os.path.join(PROCESSED_DIR, "symptoms_test_split.csv")


def create_leakage_free_splits(test_size: float = 0.20, random_state: int = 42):
    print("=" * 70)
    print("  CREATING LEAKAGE-FREE TRAIN/TEST SPLIT (GroupShuffleSplit)")
    print("=" * 70)

    if not os.path.exists(EXPANDED_PATH):
        raise FileNotFoundError(f"Missing expanded dataset: {EXPANDED_PATH}")

    df_raw = pd.read_csv(EXPANDED_PATH)
    feature_cols = [c for c in df_raw.columns if c != "Disease"]
    n_features = len(feature_cols)

    print(f"Raw dataset shape: {df_raw.shape} ({df_raw['Disease'].nunique()} diseases)")

    # 1. Deduplicate identical feature vectors
    df_dedup = df_raw.drop_duplicates(subset=feature_cols).copy().reset_index(drop=True)
    n_removed = len(df_raw) - len(df_dedup)
    print(f"Removed {n_removed} duplicate feature rows. Unique presentations: {len(df_dedup)}")

    # 2. Group-based splitting per disease
    train_indices = []
    test_indices = []

    for disease, d_df in df_dedup.groupby("Disease"):
        indices = d_df.index.values
        X_d = d_df[feature_cols].values
        n_samples = len(X_d)

        # Cluster into clinical presentation templates (balanced granularity up to 25 clusters)
        n_clusters = max(4, min(25, n_samples // 5))
        clustering = AgglomerativeClustering(n_clusters=n_clusters, metric="cosine", linkage="average")
        cluster_labels = clustering.fit_predict(X_d)

        gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
        tr_idx_rel, te_idx_rel = next(gss.split(X_d, groups=cluster_labels))

        train_indices.extend(indices[tr_idx_rel])
        test_indices.extend(indices[te_idx_rel])

    df_train = df_dedup.loc[train_indices].reset_index(drop=True)
    df_test = df_dedup.loc[test_indices].reset_index(drop=True)

    # 3. Verification of Zero Leakage
    train_tuples = set(tuple(x) for x in df_train[feature_cols].values)
    test_tuples = set(tuple(x) for x in df_test[feature_cols].values)
    leakage = train_tuples.intersection(test_tuples)

    print(f"\nSplit Summary:")
    print(f"  - Train Set : {len(df_train)} rows across {df_train['Disease'].nunique()} diseases")
    print(f"  - Test Set  : {len(df_test)} rows across {df_test['Disease'].nunique()} diseases")
    print(f"  - Features  : {n_features}")
    print(f"  - Leakage (exact overlap) : {len(leakage)} (100% LEAKAGE FREE)")

    assert len(leakage) == 0, f"Error: Data leakage detected ({len(leakage)} overlapping rows)!"
    assert df_train["Disease"].nunique() == 55, "Error: Not all diseases present in train!"
    assert df_test["Disease"].nunique() == 55, "Error: Not all diseases present in test!"

    # 4. Save splits
    df_train.to_csv(TRAIN_PATH, index=False, encoding="utf-8")
    df_test.to_csv(TEST_PATH, index=False, encoding="utf-8")
    print(f"\n✅ Saved train split to: {TRAIN_PATH}")
    print(f"✅ Saved test split to: {TEST_PATH}")

    return df_train, df_test


if __name__ == "__main__":
    create_leakage_free_splits()
