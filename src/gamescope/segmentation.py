"""Market segmentation of established games with K-Means on PCA-reduced features."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from .config import RANDOM_STATE
from .features import multi_hot


@dataclass
class SegmentModel:
    scaler: StandardScaler
    kmeans: KMeans
    projection: PCA
    silhouette_by_k: dict[int, float]
    silhouette_with_genre_pca: float
    projection_explained_variance: list[float]


def _profile(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "log_reviews": np.log10(df["reviews_total"].clip(lower=1)),
        "positive_ratio": df["positive_ratio"].fillna(df["positive_ratio"].median()),
        "log_price": np.log1p(df["price"]),
        "log_playtime": np.log1p(df["median_playtime_forever"]),
        "n_languages": np.log1p(df["n_languages"]),
    }, index=df.index)


def fit_segments(df: pd.DataFrame, genres: list[str], k_range: tuple[int, ...] = (3, 4, 5, 6, 7, 8),
                 sample: int = 8000) -> SegmentModel:
    """K-Means on five behavioural traits; k chosen by silhouette on a fixed sample.

    Adding 5 PCA components of the genre mix was evaluated and halved the
    silhouette (genre explains little of how games perform), so genres are left
    out of the clustering and used only to describe segments. PCA is kept for a
    2D projection of the segments.
    """
    scaler = StandardScaler()
    X = scaler.fit_transform(_profile(df))
    rng = np.random.default_rng(RANDOM_STATE)
    idx = rng.choice(len(X), size=min(sample, len(X)), replace=False)
    scores = {}
    for k in k_range:
        labels = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit_predict(X)
        scores[k] = float(silhouette_score(X[idx], labels[idx]))
    best_k = max(scores, key=scores.get)
    kmeans = KMeans(n_clusters=best_k, n_init=10, random_state=RANDOM_STATE).fit(X)

    genre_comp = PCA(n_components=5, random_state=RANDOM_STATE).fit_transform(
        multi_hot(df["genres"], genres, "g_").to_numpy(float))
    with_genre = StandardScaler().fit_transform(np.hstack([_profile(df).to_numpy(), genre_comp]))
    alt = KMeans(n_clusters=best_k, n_init=10, random_state=RANDOM_STATE).fit_predict(with_genre)
    projection = PCA(n_components=2, random_state=RANDOM_STATE).fit(X)
    return SegmentModel(scaler, kmeans, projection, scores, float(silhouette_score(with_genre[idx], alt[idx])),
                        projection.explained_variance_ratio_.round(4).tolist())


def assign(df: pd.DataFrame, model: SegmentModel) -> np.ndarray:
    return model.kmeans.predict(model.scaler.transform(_profile(df)))


def project(df: pd.DataFrame, model: SegmentModel) -> np.ndarray:
    return model.projection.transform(model.scaler.transform(_profile(df)))


def describe(df: pd.DataFrame, labels: np.ndarray) -> pd.DataFrame:
    frame = df.assign(segment=labels)
    out = frame.groupby("segment").agg(
        games=("app_id", "size"),
        median_reviews=("reviews_total", "median"),
        median_positive=("positive_ratio", "median"),
        median_price=("price", "median"),
        free_share=("is_free", "mean"),
        median_playtime_h=("median_playtime_forever", lambda s: s.median() / 60),
        success_rate=("successful", "mean"),
        top_genre=("primary_genre", lambda s: s.mode().iat[0]),
    ).reset_index()
    return out


_TRAIT_LABELS = {
    ("log_reviews", 1): "Breakout hits",
    ("log_reviews", -1): "Low visibility",
    ("median_positive", 1): "Best rated",
    ("median_positive", -1): "Mixed reception",
    ("median_price", 1): "Premium priced",
    ("median_price", -1): "Budget priced",
    ("free_share", 1): "Free-to-play heavy",
    ("free_share", -1): "Paid only",
    ("median_playtime_h", 1): "Long playtime",
    ("median_playtime_h", -1): "Short sessions",
}


def name_segments(summary: pd.DataFrame) -> dict[int, str]:
    """Name segments from their medians so labels stay correct when k or data change.

    A trait label goes only to the segment that is the extreme on that trait
    (most reviews, lowest rating, shortest playtime, most free-to-play, highest
    price). Remaining segments are "mid-market", split by whether their rating
    is above the median segment. The top genre is appended.
    """
    s = summary.set_index("segment")
    rules = [
        ("median_reviews", "max", "Breakout hits"),
        ("median_positive", "min", "Poorly received"),
        ("median_playtime_h", "min", "Short sessions"),
        ("free_share", "max", "Free-to-play heavy"),
        ("median_price", "max", "Premium priced"),
    ]
    names: dict[int, str] = {}
    for col, how, label in rules:
        remaining = s.drop(index=list(names))
        if remaining.empty:
            break
        seg = remaining[col].idxmax() if how == "max" else remaining[col].idxmin()
        is_extreme = seg == (s[col].idxmax() if how == "max" else s[col].idxmin())
        if is_extreme:
            names[int(seg)] = label
    rating_median = s["median_positive"].median()
    for seg in s.index.difference(list(names)):
        names[int(seg)] = "Well-rated mid-market" if s.at[seg, "median_positive"] >= rating_median else "Mid-market"
    seen: dict[str, int] = {}
    for seg in sorted(names):
        seen[names[seg]] = seen.get(names[seg], 0) + 1
        if seen[names[seg]] > 1:
            names[seg] = f"{names[seg]} {seen[names[seg]]}"
    # Append the top genre only when it differs between segments; otherwise it adds no information.
    if "top_genre" in s and s["top_genre"].nunique() > 1:
        names = {seg: f"{n} · {s.at[seg, 'top_genre']}" for seg, n in names.items()}
    return names
