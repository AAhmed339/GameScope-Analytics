-- GameScope star schema (SQLite). Grain of fact_game: one row per Steam app.
-- Genres and categories are many-to-many, resolved through bridge tables.

PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS v_game;
DROP VIEW IF EXISTS v_genre_year;
DROP TABLE IF EXISTS bridge_game_category;
DROP TABLE IF EXISTS bridge_game_genre;
DROP TABLE IF EXISTS fact_game;
DROP TABLE IF EXISTS dim_category;
DROP TABLE IF EXISTS dim_genre;
DROP TABLE IF EXISTS dim_developer;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_date (
    date_key      INTEGER PRIMARY KEY,           -- yyyymmdd
    full_date     TEXT    NOT NULL,
    year          INTEGER NOT NULL,
    quarter       INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month         INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12)
);

CREATE TABLE dim_developer (
    developer_key INTEGER PRIMARY KEY,
    developer     TEXT    NOT NULL UNIQUE
);

CREATE TABLE dim_genre (
    genre_key INTEGER PRIMARY KEY,
    genre     TEXT    NOT NULL UNIQUE
);

CREATE TABLE dim_category (
    category_key INTEGER PRIMARY KEY,
    category     TEXT    NOT NULL UNIQUE
);

CREATE TABLE fact_game (
    app_id              INTEGER PRIMARY KEY,
    name                TEXT    NOT NULL,
    date_key            INTEGER NOT NULL REFERENCES dim_date (date_key),
    developer_key       INTEGER NOT NULL REFERENCES dim_developer (developer_key),
    publisher           TEXT,
    price               REAL    NOT NULL CHECK (price >= 0),
    is_free             INTEGER NOT NULL CHECK (is_free IN (0, 1)),
    positive            INTEGER NOT NULL CHECK (positive >= 0),
    negative            INTEGER NOT NULL CHECK (negative >= 0),
    reviews_total       INTEGER NOT NULL,
    positive_ratio      REAL,
    rating_lower_bound  REAL,
    owners_low          INTEGER,
    owners_high         INTEGER,
    peak_ccu            INTEGER,
    median_playtime_min INTEGER,
    metacritic_score    INTEGER,
    n_languages         INTEGER,
    supports_arabic     INTEGER,
    successful          INTEGER NOT NULL CHECK (successful IN (0, 1))
);

CREATE TABLE bridge_game_genre (
    app_id    INTEGER NOT NULL REFERENCES fact_game (app_id),
    genre_key INTEGER NOT NULL REFERENCES dim_genre (genre_key),
    PRIMARY KEY (app_id, genre_key)
);

CREATE TABLE bridge_game_category (
    app_id       INTEGER NOT NULL REFERENCES fact_game (app_id),
    category_key INTEGER NOT NULL REFERENCES dim_category (category_key),
    PRIMARY KEY (app_id, category_key)
);

CREATE INDEX ix_game_date ON fact_game (date_key);
CREATE INDEX ix_game_dev ON fact_game (developer_key);
CREATE INDEX ix_bridge_genre ON bridge_game_genre (genre_key);
