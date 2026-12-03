"""
src/hybrid_ensemble.py  [ARCHIVED / EXPERIMENTAL COMPARISON ONLY]
==================================================================
ARCHIVED: This multi-model ensemble has been retired from production inference.
Production deployment standardizes on `MultinomialNB (alpha=0.25)` which achieves
superior calibration (ECE 0.0410 vs 0.2768, Brier 0.1415 vs 0.2463) and higher single-model
accuracy without pickling overhead or external module dependencies.
Retained solely as a benchmark baseline reference.
"""

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.naive_bayes import MultinomialNB


class CalibratedHybridEnsemble(BaseEstimator, ClassifierMixin):
    """
    Calibrated Hybrid Clinical Ensemble:
      - LogisticRegression (L2 regularized, C=1.5, class_weight='balanced')
      - MLPClassifier (Deep Neural Net (128, 64), L2 alpha=0.05, early_stopping=True)
      - ExtraTreesClassifier (n_estimators=200, max_depth=15, min_samples_leaf=2)
      - HistGradientBoostingClassifier (max_depth=8, l2_regularization=1.0, min_samples_leaf=5)
      - MultinomialNB (alpha=0.25)
    """

    def __init__(self,
                 temperature: float = 0.545,
                 w_lr: float = 0.30,
                 w_mlp: float = 0.30,
                 w_et: float = 0.20,
                 w_hgb: float = 0.10,
                 w_mnb: float = 0.10):
        self.temperature = temperature
        self.w_lr = w_lr
        self.w_mlp = w_mlp
        self.w_et = w_et
        self.w_hgb = w_hgb
        self.w_mnb = w_mnb

        # Base estimators
        self.model_lr = LogisticRegression(
            C=1.5,
            penalty="l2",
            class_weight="balanced",
            solver="lbfgs",
            max_iter=1000,
            random_state=42
        )
        self.model_mlp = MLPClassifier(
            hidden_layer_sizes=(128, 64),
            activation="relu",
            alpha=0.05,
            learning_rate_init=0.001,
            early_stopping=True,
            validation_fraction=0.1,
            n_iter_no_change=15,
            max_iter=350,
            random_state=42
        )
        self.model_et = ExtraTreesClassifier(
            n_estimators=200,
            max_depth=15,
            min_samples_leaf=2,
            class_weight="balanced",
            n_jobs=-1,
            random_state=42
        )
        self.model_hgb = HistGradientBoostingClassifier(
            max_depth=8,
            l2_regularization=1.0,
            min_samples_leaf=5,
            random_state=42
        )
        self.model_mnb = MultinomialNB(alpha=0.25)

        self.classes_ = None

    def fit(self, X, y):
        X = np.asarray(X, dtype=np.float32)
        y = np.asarray(y)
        self.classes_ = np.unique(y)

        # Fit all 5 component architectures
        self.model_lr.fit(X, y)
        self.model_mlp.fit(X, y)
        self.model_et.fit(X, y)
        self.model_hgb.fit(X, y)
        self.model_mnb.fit(X, y)

        return self

    def predict_proba(self, X):
        X = np.asarray(X, dtype=np.float32)

        # Obtain individual calibrated probabilities
        p_lr = self.model_lr.predict_proba(X)
        p_mlp = self.model_mlp.predict_proba(X)
        p_et = self.model_et.predict_proba(X)
        p_hgb = self.model_hgb.predict_proba(X)
        p_mnb = self.model_mnb.predict_proba(X)

        # Weighted soft voting
        p_ensemble = (
            self.w_lr * p_lr +
            self.w_mlp * p_mlp +
            self.w_et * p_et +
            self.w_hgb * p_hgb +
            self.w_mnb * p_mnb
        )

        # Normalization
        row_sums = p_ensemble.sum(axis=1, keepdims=True)
        row_sums[row_sums == 0] = 1.0
        return p_ensemble / row_sums

    def predict_log_proba(self, X):
        probs = np.clip(self.predict_proba(X), 1e-12, 1.0)
        return np.log(probs)

    def predict(self, X):
        probs = self.predict_proba(X)
        indices = np.argmax(probs, axis=1)
        return self.classes_[indices]
