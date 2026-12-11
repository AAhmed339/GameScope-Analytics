"""Export the SQLite star schema to CSV files for Power BI (UTF-8 with BOM).

Usage: python scripts/export_powerbi.py   (run scripts/run_pipeline.py first)
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "gamescope.db"
OUT = ROOT / "data" / "processed" / "powerbi"
TABLES = [
    "dim_date", "dim_developer", "dim_genre", "dim_category",
    "fact_game", "bridge_game_genre", "bridge_game_category",
]


def main() -> None:
    if not DB.exists():
        raise SystemExit("gamescope.db not found: run scripts/run_pipeline.py first")
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    for t in TABLES:
        df = pd.read_sql(f"SELECT * FROM {t}", con)  # noqa: S608 - fixed allow-list of table names
        df.to_csv(OUT / f"{t}.csv", index=False, encoding="utf-8-sig")
        print(f"{t}: {len(df):,} rows")


if __name__ == "__main__":
    main()
