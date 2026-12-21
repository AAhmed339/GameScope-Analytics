"""Pre-launch success estimate for a hypothetical game (used by the app)."""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from .config import PATHS
from .features import build_matrix


class InvalidGameError(ValueError):
    pass


@dataclass
class GameConcept:
    price: float
    genres: list[str]
    categories: list[str] = field(default_factory=list)
    n_languages: int = 1
    n_audio_languages: int = 0
    supports_arabic: bool = False
    windows: bool = True
    mac: bool = False
    linux: bool = False
    about_words: int = 300
    n_screenshots: int = 8
    n_movies: int = 1
    achievements: int = 0
    dev_prior_releases: int = 0
    self_published: bool = True
    release_month: int = 10
    required_age: int = 0

    def validate(self) -> None:
        if not 0 <= self.price <= 200:
            raise InvalidGameError("price must be between 0 and 200")
        if not self.genres:
            raise InvalidGameError("choose at least one genre")
        if not 1 <= self.release_month <= 12:
            raise InvalidGameError("release month must be 1-12")
        if not 1 <= self.n_languages <= 120 or not 0 <= self.n_audio_languages <= self.n_languages:
            raise InvalidGameError("languages: 1-120, audio languages cannot exceed supported languages")
        for name in ("about_words", "n_screenshots", "n_movies", "achievements", "dev_prior_releases"):
            if getattr(self, name) < 0:
                raise InvalidGameError(f"{name} cannot be negative")
        if self.required_age not in (0, 12, 13, 16, 17, 18):
            raise InvalidGameError("required age must be 0, 12, 13, 16, 17 or 18")
        if not (self.windows or self.mac or self.linux):
            raise InvalidGameError("select at least one platform")

    def to_frame(self) -> pd.DataFrame:
        row = {k: getattr(self, k) for k in self.__dataclass_fields__}
        row["is_free"] = self.price == 0
        return pd.DataFrame([row])


def load(path: Path = PATHS.model) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found; run scripts/run_pipeline.py")
    # The committed model was saved with scikit-learn 1.5.2 and XGBoost 2.1.3 (Python 3.12 pins). Python 3.13+
    # installs scikit-learn 1.7.2 and XGBoost 3.1.3, which both warn on unpickling. Scores are identical across
    # both versions; tests/test_model_compat.py checks reference scores, so real drift fails the build.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Trying to unpickle estimator")
        warnings.filterwarnings("ignore", message=".*If you are loading a serialized model")
        return joblib.load(path)


def predict(artifact: dict, concepts: list[GameConcept]) -> np.ndarray:
    for c in concepts:
        c.validate()
    frame = pd.concat([c.to_frame() for c in concepts], ignore_index=True)
    X = build_matrix(frame, artifact["genres"], artifact["categories"])[artifact["columns"]]
    return artifact["pipeline"].predict_proba(X)[:, 1]


def price_curve(artifact: dict, concept: GameConcept, prices: np.ndarray) -> pd.DataFrame:
    """What-if: same concept at different prices (other inputs held fixed)."""
    variants = [GameConcept(**{**concept.__dict__, "price": float(p)}) for p in prices]
    return pd.DataFrame({"price": prices, "probability": predict(artifact, variants)})
