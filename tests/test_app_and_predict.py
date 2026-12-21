import pytest

from gamescope.config import PATHS

pytestmark = pytest.mark.skipif(not PATHS.model.exists(), reason="run scripts/run_pipeline.py first")


@pytest.fixture(scope="module")
def art():
    from gamescope.predict import load

    return load()


def test_prediction_in_range_and_validation(art):
    from gamescope.predict import GameConcept, InvalidGameError, predict

    p = predict(art, [GameConcept(price=9.99, genres=["Indie"])])
    assert 0 <= p[0] <= 1
    for bad in (dict(price=-1, genres=["Indie"]), dict(price=5, genres=[]), dict(price=5, genres=["Indie"],
                n_languages=2, n_audio_languages=3), dict(price=5, genres=["Indie"], windows=False)):
        with pytest.raises(InvalidGameError):
            predict(art, [GameConcept(**bad)])


def test_price_curve_shape(art):
    import numpy as np

    from gamescope.predict import GameConcept, price_curve

    curve = price_curve(art, GameConcept(price=10, genres=["Strategy"]), np.array([0, 10, 30]))
    assert len(curve) == 3 and curve["probability"].between(0, 1).all()


def test_i18n_keys():
    from i18n import T

    assert T["ar"].keys() == T["en"].keys()


@pytest.mark.parametrize("lang", ["ar", "en"])
def test_app_pages(lang):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(PATHS.games.parents[2] / "app" / "streamlit_app.py"), default_timeout=180)
    at.run()
    assert not at.exception
    at.sidebar.radio[0].set_value(lang).run()
    at.sidebar.multiselect[1].set_value(["$10-20", "$20-40"]).run()  # price-band filter
    assert not at.exception
    for page in ["market", "genres", "segments", "explore", "method", "predict"]:
        at.radio(key="nav").set_value(page).run()
        assert not at.exception, page
    at.button[-1].click().run()  # submit the estimator form
    assert not at.exception
