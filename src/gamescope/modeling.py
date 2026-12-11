"""Pre-launch success classifier with a temporal split."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import loguniform, randint, uniform
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import PredefinedSplit, RandomizedSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from .config import MODEL_YEARS, RANDOM_STATE, TEST_YEAR, TRAIN_END_YEAR, VALID_YEAR
from .logging_utils import get_logger

log = get_logger(__name__)


@dataclass
class TemporalSplit:
    X_train: pd.DataFrame
    y_train: pd.Series
    X_valid: pd.DataFrame
    y_valid: pd.Series
    X_test: pd.DataFrame
    y_test: pd.Series


def temporal_split(X: pd.DataFrame, y: pd.Series, years: pd.Series) -> TemporalSplit:
    in_window = years.between(*MODEL_YEARS)
    tr = in_window & (years <= TRAIN_END_YEAR)
    va = years == VALID_YEAR
    te = years == TEST_YEAR
    return TemporalSplit(X[tr], y[tr], X[va], y[va], X[te], y[te])


def candidates(n_features: int, scale_pos_weight: float) -> dict[str, tuple[Pipeline, dict, int]]:
    return {
        "Baseline (prior)": (Pipeline([("clf", DummyClassifier(strategy="prior"))]), {}, 0),
        "Logistic Regression": (Pipeline([
            ("scale", StandardScaler()),
            ("clf", LogisticRegression(max_iter=3000, random_state=RANDOM_STATE)),
        ]), {"clf__C": loguniform(1e-3, 10)}, 8),
        # PCA compresses the ~45 sparse genre/category indicators; kept as a
        # separate candidate to test whether dimensionality reduction helps.
        "Logistic Regression + PCA": (Pipeline([
            ("scale", StandardScaler()),
            ("pca", PCA(random_state=RANDOM_STATE)),
            ("clf", LogisticRegression(max_iter=3000, random_state=RANDOM_STATE)),
        ]), {"pca__n_components": randint(8, min(40, n_features)), "clf__C": loguniform(1e-3, 10)}, 8),
        "Random Forest": (Pipeline([
            ("clf", RandomForestClassifier(n_jobs=-1, random_state=RANDOM_STATE, class_weight="balanced_subsample")),
        ]), {
            "clf__n_estimators": randint(200, 400),
            "clf__max_depth": randint(6, 18),
            "clf__min_samples_leaf": randint(5, 50),
            "clf__max_features": uniform(0.1, 0.4),
        }, 8),
        "XGBoost": (Pipeline([
            ("clf", XGBClassifier(tree_method="hist", eval_metric="logloss", n_jobs=-1,
                                  random_state=RANDOM_STATE, scale_pos_weight=scale_pos_weight)),
        ]), {
            "clf__n_estimators": randint(200, 600),
            "clf__learning_rate": loguniform(0.02, 0.2),
            "clf__max_depth": randint(3, 8),
            "clf__min_child_weight": randint(1, 30),
            "clf__subsample": uniform(0.6, 0.4),
            "clf__colsample_bytree": uniform(0.4, 0.6),
            "clf__reg_lambda": loguniform(0.1, 20),
        }, 20),
    }


def tune(pipe: Pipeline, space: dict, n_iter: int, split: TemporalSplit) -> tuple[Pipeline, dict, float]:
    """Hyperparameters are scored on the 2022 cohort (PredefinedSplit), not on
    shuffled folds, so tuning respects time order as well. The winner is refit on
    train + validation before the single evaluation on 2023."""
    X = pd.concat([split.X_train, split.X_valid])
    y = pd.concat([split.y_train, split.y_valid])
    if not space:
        return pipe.fit(X, y), {}, float("nan")
    fold = np.r_[np.full(len(split.X_train), -1), np.zeros(len(split.X_valid))]
    search = RandomizedSearchCV(pipe, space, n_iter=n_iter, scoring="average_precision", cv=PredefinedSplit(fold),
                                random_state=RANDOM_STATE, n_jobs=1, refit=True)
    search.fit(X, y)
    params = {k: v.item() if isinstance(v, np.generic) else v for k, v in search.best_params_.items()}
    return search.best_estimator_, params, float(search.best_score_)


def threshold_for_f1(y: pd.Series, proba: np.ndarray) -> float:
    p, r, t = precision_recall_curve(y, proba)
    f1 = 2 * p * r / np.clip(p + r, 1e-12, None)
    return float(t[np.argmax(f1[:-1])])


def evaluate(y: pd.Series, proba: np.ndarray, threshold: float, k_values=(100, 500)) -> dict:
    pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    order = np.argsort(-proba)
    yv = np.asarray(y)
    out = {
        "roc_auc": float(roc_auc_score(y, proba)),
        "pr_auc": float(average_precision_score(y, proba)),
        "prevalence": float(yv.mean()),
        "threshold": float(threshold),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }
    # Ranking view: a publisher scouting titles reviews a short list, so
    # precision among the top-K scored games is the most actionable number.
    for k in k_values:
        out[f"precision_at_{k}"] = float(yv[order[:k]].mean())
        out[f"recall_at_{k}"] = float(yv[order[:k]].sum() / max(yv.sum(), 1))
    return out
