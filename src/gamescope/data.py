"""Download, validation and cleaning of the Steam games snapshot."""

from __future__ import annotations

import re
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from .config import DATASET_URL, PATHS, SUCCESS_MIN_POSITIVE, SUCCESS_MIN_REVIEWS
from .logging_utils import get_logger

log = get_logger(__name__)

RAW_COLUMNS = [
    "appID", "name", "release_date", "estimated_owners", "peak_ccu", "required_age", "price", "dlc_count",
    "detailed_description", "supported_languages", "full_audio_languages", "windows", "mac", "linux",
    "metacritic_score", "positive", "negative", "achievements", "recommendations",
    "average_playtime_forever", "median_playtime_forever", "developers", "publishers", "categories", "genres",
    "screenshots", "movies",
]
LIST_COLUMNS = ["developers", "publishers", "categories", "genres", "screenshots", "movies"]
# Steam sometimes stores non-game software alongside games; these genres are excluded.
NON_GAME_GENRES = {
    "Utilities", "Design & Illustration", "Animation & Modeling", "Video Production", "Audio Production",
    "Photo Editing", "Software Training", "Web Publishing", "Education", "Accounting", "Game Development",
}


class DataValidationError(ValueError):
    pass


def download_raw(dest: Path = PATHS.raw, url: str = DATASET_URL, timeout: int = 300) -> Path:
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    log.info("Downloading %s", url)
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=timeout) as resp, tmp.open("wb") as fh:  # noqa: S310 - fixed https URL
        while chunk := resp.read(1 << 20):
            fh.write(chunk)
    tmp.rename(dest)
    return dest


def load_raw(path: Path = PATHS.raw) -> pd.DataFrame:
    df = pd.read_parquet(path)
    missing = set(RAW_COLUMNS) - set(df.columns)
    if missing:
        raise DataValidationError(f"missing columns: {sorted(missing)}")
    return df[RAW_COLUMNS]


def _as_list(value) -> list[str]:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return []
    if isinstance(value, (list, tuple, np.ndarray)):
        items = [str(v).strip() for v in value if str(v).strip()]
    else:
        # Language fields arrive as numpy-repr strings: "['English' 'French']".
        items = re.findall(r"'([^']+)'", str(value))
    return list(dict.fromkeys(items))  # some games repeat a category; keep order, drop repeats


def _owners_bounds(text: pd.Series) -> tuple[pd.Series, pd.Series]:
    parts = text.fillna("0 - 0").str.split(" - ", expand=True)
    return pd.to_numeric(parts[0], errors="coerce"), pd.to_numeric(parts[1], errors="coerce")


def quality_report(df: pd.DataFrame) -> dict:
    reviews = df["positive"] + df["negative"]
    return {
        "rows": int(len(df)),
        "duplicate_app_ids": int(df["appID"].duplicated().sum()),
        "missing_names": int(df["name"].isna().sum() + (df["name"].astype(str).str.strip() == "").sum()),
        "unparseable_release_dates": int(pd.to_datetime(df["release_date"], errors="coerce", format="mixed")
                                         .isna().sum()),
        "games_without_reviews": int((reviews == 0).sum()),
        "price_above_100": int((df["price"] > 100).sum()),
        "negative_prices": int((df["price"] < 0).sum()),
        "owner_range_0_0": int((df["estimated_owners"] == "0 - 0").sum()),
        "non_game_software": int(df["genres"].map(lambda g: bool(set(_as_list(g)) & NON_GAME_GENRES)
                                                  and not set(_as_list(g)) - NON_GAME_GENRES).sum()),
    }


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Return one tidy row per game. Rules (documented in data/README.md):

    - drop rows without a name or an unparseable release date;
    - drop software whose genres are all non-game genres (tools, editors);
    - keep games with 0 reviews: they are the majority of Steam and matter for
      market-level questions, but positive_ratio is left missing for them;
    - prices above 100 USD are kept but flagged (bundles and niche simulators).
    """
    df = raw.copy()
    if df["appID"].duplicated().any():
        raise DataValidationError("appID must be unique")
    df["name"] = df["name"].astype(str).str.strip()
    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce", format="mixed")
    df = df[(df["name"] != "") & (df["name"] != "None") & df["release_date"].notna()]

    for col in LIST_COLUMNS:
        df[col] = df[col].map(_as_list)
    genres_only_tools = df["genres"].map(lambda g: bool(g) and not set(g) - NON_GAME_GENRES)
    df = df[~genres_only_tools].copy()

    df["app_id"] = df.pop("appID").astype(int)
    df["release_year"] = df["release_date"].dt.year
    df["release_month"] = df["release_date"].dt.month
    df["reviews_total"] = df["positive"] + df["negative"]
    df["positive_ratio"] = (df["positive"] / df["reviews_total"]).where(df["reviews_total"] > 0)
    df["rating_lower_bound"] = wilson_lower_bound(df["positive"], df["reviews_total"])
    df["owners_low"], df["owners_high"] = _owners_bounds(df["estimated_owners"])
    df["owners_mid"] = (df["owners_low"] + df["owners_high"]) / 2
    df["is_free"] = df["price"] == 0
    df["price_flag_high"] = df["price"] > 100
    df["n_languages"] = df["supported_languages"].map(lambda v: len(_as_list(v)))
    df["n_audio_languages"] = df["full_audio_languages"].map(lambda v: len(_as_list(v)))
    df["supports_arabic"] = df["supported_languages"].map(lambda v: "Arabic" in _as_list(v))
    df["about_words"] = df["detailed_description"].fillna("").str.split().str.len()
    df["n_screenshots"] = df["screenshots"].str.len()
    df["n_movies"] = df["movies"].str.len()
    df["developer"] = df["developers"].map(lambda v: v[0] if v else "Unknown")
    df["publisher"] = df["publishers"].map(lambda v: v[0] if v else "Unknown")
    df["self_published"] = df["developer"] == df["publisher"]
    df["primary_genre"] = df["genres"].map(lambda v: v[0] if v else "Unknown")
    df["successful"] = ((df["reviews_total"] >= SUCCESS_MIN_REVIEWS)
                        & (df["positive_ratio"] >= SUCCESS_MIN_POSITIVE)).astype(int)
    df["dev_prior_releases"] = prior_release_count(df)
    df["price_band"] = pd.cut(df["price"], [-0.01, 0, 4.99, 9.99, 19.99, 39.99, 10_000],
                              labels=["Free", "<$5", "$5-10", "$10-20", "$20-40", "$40+"]).astype(str)
    df = df.drop(columns=["detailed_description", "supported_languages", "full_audio_languages",
                          "screenshots", "movies", "developers", "publishers"])
    return df.reset_index(drop=True)


def wilson_lower_bound(positive: pd.Series, total: pd.Series, z: float = 1.96) -> pd.Series:
    """Lower bound of the 95% Wilson interval for the positive share.

    Ranks games by rating while penalising small samples: 9/10 positive ranks
    below 900/1000 positive.
    """
    n = total.astype(float)
    p = np.divide(positive, n, out=np.zeros(len(n)), where=n > 0)
    centre = p + z**2 / (2 * n.clip(lower=1))
    margin = z * np.sqrt((p * (1 - p) + z**2 / (4 * n.clip(lower=1))) / n.clip(lower=1))
    out = (centre - margin) / (1 + z**2 / n.clip(lower=1))
    return pd.Series(np.where(n > 0, out, np.nan), index=total.index)


def prior_release_count(df: pd.DataFrame) -> pd.Series:
    """Number of games the same developer released strictly before this one.

    Known before launch, so it is a leakage-free proxy for studio experience.
    Same-day releases do not count as prior.
    """
    ordered = df[["developer", "release_date"]].reset_index()
    ordered = ordered.sort_values(["developer", "release_date"])
    # rank(method="min") gives the count of strictly earlier releases + 1
    ordered["prior"] = ordered.groupby("developer")["release_date"].rank(method="min").astype(int) - 1
    ordered.loc[ordered["developer"] == "Unknown", "prior"] = 0
    return ordered.set_index("index")["prior"].reindex(df.index)
