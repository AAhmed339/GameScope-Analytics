import pytest

from gamescope import data as d
from gamescope.config import PATHS
from gamescope.database import build_database, load_named_queries, run_query


@pytest.fixture
def db(tmp_path, raw_games):
    games = d.clean(raw_games)
    return build_database(games, tmp_path / "t.db", PATHS.sql_dir), games


def test_all_queries_run(db):
    path, _ = db
    q = load_named_queries()
    assert len(q) >= 10
    for sql in q.values():
        run_query(sql, path)  # must not raise; small fixture may return empty sets for filtered queries


def test_integrity(db):
    path, _ = db
    assert run_query(load_named_queries()["integrity_checks"], path)["failures"].sum() == 0


def test_kpis_match_pandas(db):
    path, games = db
    k = run_query(load_named_queries()["market_kpis"], path).iloc[0]
    assert k["games"] == len(games)
    assert k["hits"] == games["successful"].sum()
    assert k["free_share"] == pytest.approx(games["is_free"].mean(), abs=1e-4)


def test_bridge_counts(db):
    path, games = db
    n = run_query("SELECT COUNT(*) AS n FROM bridge_game_genre", path)["n"].iat[0]
    assert n == games["genres"].str.len().sum()
