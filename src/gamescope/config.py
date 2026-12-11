from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(os.getenv("GAMESCOPE_ROOT", Path(__file__).resolve().parents[2]))


@dataclass(frozen=True)
class Paths:
    raw: Path = ROOT / "data" / "raw" / "steam_games.parquet"
    games: Path = ROOT / "data" / "processed" / "games.csv.gz"
    database: Path = ROOT / "data" / "processed" / "gamescope.db"
    sql_dir: Path = ROOT / "sql"
    model: Path = ROOT / "models" / "success_model.joblib"
    segments: Path = ROOT / "models" / "segments.joblib"
    metrics: Path = ROOT / "reports" / "metrics.json"
    figures: Path = ROOT / "reports" / "figures"


PATHS = Paths()
DATASET_URL = os.getenv(
    "GAMESCOPE_DATASET_URL",
    "https://huggingface.co/datasets/FronkonGames/steam-games-dataset/resolve/main/data/train-00000-of-00001.parquet",
)
RANDOM_STATE = 42

# Success definition. 500 reviews is roughly 15k-30k copies under the common
# reviews-to-sales heuristic; 75% positive is Steam's "Mostly Positive" floor.
SUCCESS_MIN_REVIEWS = 500
SUCCESS_MIN_POSITIVE = 0.75

# Modelling window: games need time to accumulate reviews, so recent releases
# are excluded. Split is by release year to mimic predicting future launches.
MODEL_YEARS = (2014, 2023)
TRAIN_END_YEAR = 2021
VALID_YEAR = 2022
TEST_YEAR = 2023

TOP_GENRES = 20
TOP_CATEGORIES = 25
