import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "app"))


@pytest.fixture
def raw_games() -> pd.DataFrame:
    """Synthetic rows in the raw schema, covering the quirks seen in the real snapshot."""
    rng = np.random.default_rng(0)
    n = 300
    genres_pool = [["Action"], ["Indie", "Strategy"], ["Casual"], ["RPG", "Indie"], ["Utilities"], []]
    df = pd.DataFrame({
        "appID": np.arange(10, 10 + n).astype(str),
        "name": [f"Game {i}" for i in range(n)],
        "release_date": rng.choice(["Oct 7, 2015", "Mar 1, 2019", "Dec 24, 2022", "Jun 15, 2023"], n),
        "estimated_owners": rng.choice(["0 - 20000", "20000 - 50000", "0 - 0"], n),
        "peak_ccu": rng.integers(0, 500, n),
        "required_age": 0,
        "price": rng.choice([0.0, 4.99, 9.99, 19.99, 149.99], n),
        "dlc_count": 0,
        "detailed_description": "A game about things.",
        "supported_languages": rng.choice(["['English']", "['English' 'Arabic' 'French']"], n),
        "full_audio_languages": "['English']",
        "windows": True, "mac": rng.choice([True, False], n), "linux": False,
        "metacritic_score": 0,
        "positive": rng.integers(0, 3000, n), "negative": rng.integers(0, 600, n),
        "achievements": rng.integers(0, 40, n), "recommendations": 0,
        "average_playtime_forever": 100, "median_playtime_forever": rng.integers(0, 900, n),
        "developers": [np.array([f"Studio {i % 40}"]) for i in range(n)],
        "publishers": [np.array([f"Studio {i % 40}" if i % 3 else "Big Pub"]) for i in range(n)],
        "categories": [np.array(["Single-player", "Steam Cloud", "Single-player"]) for _ in range(n)],
        "genres": [np.array(genres_pool[i % len(genres_pool)]) for i in range(n)],
        "screenshots": [np.array(["a", "b"]) for _ in range(n)],
        "movies": [np.array([]) for _ in range(n)],
    })
    df.loc[0, "name"] = "   "
    df.loc[1, "release_date"] = "not a date"
    return df
