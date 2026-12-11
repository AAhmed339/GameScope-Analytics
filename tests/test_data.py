import numpy as np
import pandas as pd
import pytest

from gamescope import data as d


def test_quality_report(raw_games):
    q = d.quality_report(raw_games)
    assert q["rows"] == 300 and q["price_above_100"] > 0 and q["non_game_software"] == 50


def test_clean_rules(raw_games):
    out = d.clean(raw_games)
    assert out["app_id"].is_unique
    assert not out["genres"].map(lambda g: g == ["Utilities"]).any()  # tool-only rows removed
    assert (out["name"].str.strip() != "").all()
    assert out["release_date"].notna().all()
    assert out["categories"].map(lambda c: c.count("Single-player") == 1).all()  # repeats removed
    assert (out["reviews_total"] == out["positive"] + out["negative"]).all()


def test_success_rule(raw_games):
    out = d.clean(raw_games)
    expected = (out["reviews_total"] >= 500) & (out["positive_ratio"] >= 0.75)
    assert (out["successful"] == expected.astype(int)).all()


def test_positive_ratio_missing_without_reviews(raw_games):
    raw_games.loc[5, ["positive", "negative"]] = 0
    out = d.clean(raw_games)
    assert out.loc[out["reviews_total"] == 0, "positive_ratio"].isna().all()


def test_duplicate_ids_rejected(raw_games):
    raw_games.loc[3, "appID"] = raw_games.loc[2, "appID"]
    with pytest.raises(d.DataValidationError):
        d.clean(raw_games)


def test_wilson_lower_bound_penalises_small_samples():
    lb = d.wilson_lower_bound(pd.Series([9, 900, 0]), pd.Series([10, 1000, 0]))
    assert lb[0] < lb[1] and np.isnan(lb[2])
    assert lb[1] == pytest.approx(0.8797, abs=1e-3)


def test_prior_release_count_is_strictly_earlier():
    df = pd.DataFrame({
        "developer": ["A", "A", "A", "B", "Unknown"],
        "release_date": pd.to_datetime(["2020-01-01", "2021-01-01", "2021-01-01", "2020-01-01", "2020-01-01"]),
    })
    assert d.prior_release_count(df).tolist() == [0, 1, 1, 0, 0]
