import numpy as np
import pandas as pd
import pytest

from gamescope import stats
from gamescope.features import SNAPSHOT_SENSITIVE, build_matrix, multi_hot
from gamescope.modeling import evaluate, temporal_split
from gamescope.segmentation import name_segments


def test_multi_hot():
    out = multi_hot(pd.Series([["A", "B"], ["B"], []]), ["A", "B", "C"], "g_")
    assert out.to_numpy().tolist() == [[1, 1, 0], [0, 1, 0], [0, 0, 0]]


def test_matrix_has_no_post_launch_columns(raw_games):
    from gamescope import data as d

    X = build_matrix(d.clean(raw_games), ["Action"], ["Steam Cloud"])
    forbidden = {"positive", "negative", "reviews_total", "positive_ratio", "owners_low", "peak_ccu",
                 "median_playtime_forever", "metacritic_score", "successful"}
    assert not forbidden & set(X.columns)
    assert set(SNAPSHOT_SENSITIVE) <= set(X.columns)


def test_temporal_split_is_ordered():
    years = pd.Series([2014, 2018, 2021, 2022, 2023, 2024, 2012])
    X = pd.DataFrame({"a": range(7)})
    s = temporal_split(X, pd.Series([0, 1, 0, 1, 0, 1, 0]), years)
    assert years[s.X_train.index].max() <= 2021 and years[s.X_train.index].min() >= 2014
    assert set(years[s.X_valid.index]) == {2022} and set(years[s.X_test.index]) == {2023}


def test_precision_at_k():
    y = pd.Series([1, 0, 1, 0, 0])
    m = evaluate(y, np.array([0.9, 0.8, 0.7, 0.1, 0.2]), 0.5, k_values=(2,))
    assert m["precision_at_2"] == 0.5 and m["recall_at_2"] == 0.5


def test_wilson_ci():
    lo, hi = stats.wilson_ci(20, 100)
    assert lo == pytest.approx(0.1333, abs=1e-3) and hi == pytest.approx(0.2888, abs=1e-3)


def test_segment_names_unique():
    summary = pd.DataFrame({"segment": [0, 1, 2], "free_share": [0.9, 0.1, 0.0],
                            "median_reviews": [200, 300, 50000], "median_positive": [0.8, 0.6, 0.9],
                            "median_price": [0, 5, 20], "median_playtime_h": [1, 2, 3]})
    names = name_segments(summary)
    assert len(set(names.values())) == 3
    assert names[2] == "Breakout hits" and names[1] == "Poorly received" and names[0] == "Short sessions"
