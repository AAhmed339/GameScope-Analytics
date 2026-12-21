"""Reference scores for the committed model.

The committed model was trained on the Python 3.12 pins. Streamlit Community Cloud may run Python 3.13+, where
newer scikit-learn and XGBoost wheels load it. These scores were recorded on both setups and must not move.
The test is skipped when the model has been retrained (for example by the reduced pipeline in CI).
"""

import hashlib
import warnings

import pytest

from gamescope.config import PATHS

COMMITTED_SHA256 = "02c324a8168dbb817583dd24b8567575f0c2276e279921f3a927c2706c37eda5"
REFERENCE = [0.11147322505712509, 0.707813024520874, 0.05194731429219246]


def _committed_model() -> bool:
    return PATHS.model.exists() and hashlib.sha256(PATHS.model.read_bytes()).hexdigest() == COMMITTED_SHA256


pytestmark = pytest.mark.skipif(not _committed_model(), reason="model was retrained; reference scores do not apply")


def test_reference_scores_and_quiet_load():
    from gamescope.predict import GameConcept, load, predict

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        art = load()
    concepts = [
        GameConcept(price=9.99, genres=["Indie"]),
        GameConcept(price=19.99, genres=["Action", "Adventure"], n_languages=12, n_audio_languages=3,
                    achievements=40, dev_prior_releases=3),
        GameConcept(price=0, genres=["Casual"], n_languages=1),
    ]
    assert predict(art, concepts).tolist() == pytest.approx(REFERENCE, abs=1e-6)
