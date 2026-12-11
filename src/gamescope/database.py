"""Loads the cleaned frame into the SQLite star schema and runs named queries."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

from .config import PATHS
from .logging_utils import get_logger

log = get_logger(__name__)

FACT_COLUMNS = [
    "app_id", "name", "date_key", "developer_key", "publisher", "price", "is_free", "positive", "negative",
    "reviews_total", "positive_ratio", "rating_lower_bound", "owners_low", "owners_high", "peak_ccu",
    "median_playtime_forever", "metacritic_score", "n_languages", "supports_arabic", "successful",
]


def _dimension(values: pd.Series) -> dict[str, int]:
    return {v: i for i, v in enumerate(sorted(values.dropna().unique()), start=1)}


def build_database(df: pd.DataFrame, db_path: Path = PATHS.database, sql_dir: Path = PATHS.sql_dir) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    frame = df.copy()
    frame["date_key"] = frame["release_date"].dt.strftime("%Y%m%d").astype(int)
    developers = _dimension(frame["developer"])
    frame["developer_key"] = frame["developer"].map(developers)
    genres = _dimension(frame["genres"].explode())
    categories = _dimension(frame["categories"].explode())
    dates = frame[["date_key", "release_date"]].drop_duplicates("date_key")

    with sqlite3.connect(db_path) as con:
        con.executescript((sql_dir / "01_schema.sql").read_text())
        con.executemany("INSERT INTO dim_date VALUES (?, ?, ?, ?, ?)", [
            (int(k), d.strftime("%Y-%m-%d"), d.year, (d.month - 1) // 3 + 1, d.month)
            for k, d in dates.itertuples(index=False)
        ])
        con.executemany("INSERT INTO dim_developer VALUES (?, ?)", [(i, v) for v, i in developers.items()])
        con.executemany("INSERT INTO dim_genre VALUES (?, ?)", [(i, v) for v, i in genres.items()])
        con.executemany("INSERT INTO dim_category VALUES (?, ?)", [(i, v) for v, i in categories.items()])
        facts = frame[FACT_COLUMNS].astype(object).where(frame[FACT_COLUMNS].notna(), None)
        for col in ("is_free", "supports_arabic"):
            facts[col] = facts[col].astype(int)
        con.executemany(f"INSERT INTO fact_game VALUES ({','.join('?' * len(FACT_COLUMNS))})",  # noqa: S608
                        facts.itertuples(index=False))
        g = frame[["app_id", "genres"]].explode("genres").dropna()
        con.executemany("INSERT INTO bridge_game_genre VALUES (?, ?)",
                        zip(g["app_id"].astype(int), g["genres"].map(genres)))
        c = frame[["app_id", "categories"]].explode("categories").dropna()
        con.executemany("INSERT INTO bridge_game_category VALUES (?, ?)",
                        zip(c["app_id"].astype(int), c["categories"].map(categories)))
        con.executescript((sql_dir / "02_views.sql").read_text())
        con.execute("ANALYZE")
    log.info("Built %s (%d games)", db_path, len(frame))
    return db_path


def load_named_queries(path: Path = PATHS.sql_dir / "03_analysis.sql") -> dict[str, str]:
    parts = re.split(r"^-- name: (\w+)\s*$", path.read_text(), flags=re.MULTILINE)
    return {n: b.strip().rstrip(";") for n, b in zip(parts[1::2], parts[2::2])}


def run_query(sql: str, db_path: Path = PATHS.database) -> pd.DataFrame:
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as con:
        return pd.read_sql_query(sql, con)
