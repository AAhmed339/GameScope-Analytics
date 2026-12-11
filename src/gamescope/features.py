"""Pre-launch feature matrix for the success model.

Only information a studio controls or knows before release is used. Excluded on
purpose: reviews, owners, concurrent players, playtime, Metacritic, DLC count and
user tags (all observed after launch, so they would leak the outcome).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

NUMERIC = [
    "price", "required_age", "n_languages", "n_audio_languages", "about_words", "n_screenshots", "n_movies",
    "achievements", "dev_prior_releases", "release_month",
]
BOOLEAN = ["is_free", "windows", "mac", "linux", "self_published", "supports_arabic"]

# Store-page fields that the snapshot records *today*, not at launch. Successful
# games tend to add languages, achievements and media after release, so these
# can carry outcome information. The "strict" model drops them.
SNAPSHOT_SENSITIVE = [
    "n_languages", "n_audio_languages", "supports_arabic", "achievements", "n_screenshots", "n_movies",
    "about_words", "log_about_words",
]


def top_values(series_of_lists: pd.Series, k: int) -> list[str]:
    return series_of_lists.explode().dropna().value_counts().head(k).index.tolist()


def multi_hot(series_of_lists: pd.Series, vocabulary: list[str], prefix: str) -> pd.DataFrame:
    sets = series_of_lists.map(set)
    return pd.DataFrame(
        {f"{prefix}{v}": sets.map(lambda s, v=v: v in s).astype(np.int8) for v in vocabulary},
        index=series_of_lists.index,
    )


def build_matrix(df: pd.DataFrame, genres: list[str], categories: list[str]) -> pd.DataFrame:
    base = df[NUMERIC].astype(float).copy()
    base["log_price"] = np.log1p(df["price"])
    base["log_about_words"] = np.log1p(df["about_words"])
    base["log_dev_prior_releases"] = np.log1p(df["dev_prior_releases"])
    base["n_genres"] = df["genres"].str.len()
    base["n_categories"] = df["categories"].str.len()
    base[BOOLEAN] = df[BOOLEAN].astype(np.int8)
    return pd.concat([base, multi_hot(df["genres"], genres, "genre_"),
                      multi_hot(df["categories"], categories, "cat_")], axis=1)
