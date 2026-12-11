# Data

| | |
|---|---|
| Dataset | Steam Games Dataset, Fronkon Games |
| Source | Hugging Face `FronkonGames/steam-games-dataset` (file `data/train-00000-of-00001.parquet`) |
| Collected from | Steam Store API and SteamSpy (only published games; no DLC, soundtracks or videos) |
| License | MIT (dataset and scraper). Game names and store metadata belong to their publishers and Valve |
| Snapshot | Releases up to early 2026 |
| Raw rows | 124,146 games, 41 columns |
| After cleaning | 122,940 games |

`data/raw/` is not committed; `scripts/run_pipeline.py` downloads the parquet (~190 MB). The cleaned
`data/processed/games.csv.gz` is committed without descriptions, images or URLs, so the dashboard runs
without the pipeline.

## Quality findings

| Check | Result | Action |
|---|---|---|
| Duplicate `appID` | 0 | none (validated) |
| Missing / blank name | 1 | dropped |
| Unparseable release date | 0 | dropped if any |
| Software listed as games (all genres are tool genres) | 1,205 | dropped |
| Games with zero reviews | 41,195 (33%) | kept; `positive_ratio` left missing |
| Price above $100 | 313 | kept, flagged (`price_flag_high`) |
| Owner range "0 - 0" | 23,033 | kept; owner bounds are SteamSpy estimates and coarse |
| Repeated categories within one game | present | de-duplicated |
| Duplicate titles | 1,172 | kept: different apps (remasters, regional editions) |

## Definitions

- **reviews_total** = positive + negative Steam user reviews.
- **positive_ratio** = positive / reviews_total (missing when there are no reviews).
- **rating_lower_bound**: lower bound of the 95% Wilson interval, used to rank by rating without small-sample noise.
- **successful (hit)**: `reviews_total ≥ 500` **and** `positive_ratio ≥ 0.75`. 500 reviews corresponds to
  roughly 15k–30k copies under the commonly cited reviews-to-sales ratio. 75% is the floor of Steam's
  "Mostly Positive" band. The definition is fixed in `config.py` and checked in SQL (`integrity_checks`).
- **dev_prior_releases**: games the same developer released strictly before this one.

## Data dictionary (`games.csv.gz`)

| Column | Type | Notes |
|---|---|---|
| app_id | int | Steam application id |
| name, developer, publisher | str | first listed developer/publisher |
| release_date, release_year | date, int | |
| price, price_band | float, str | USD at snapshot (not launch price; discounts not available) |
| is_free | bool | |
| genres, categories | str | pipe-separated lists |
| primary_genre | str | first listed genre |
| positive, negative, reviews_total, positive_ratio, rating_lower_bound | | see definitions |
| owners_low, owners_high | int | SteamSpy owner range |
| peak_ccu | int | peak concurrent users (SteamSpy, recent window) |
| median_playtime_forever | int | minutes |
| metacritic_score | int | 0 = none |
| n_languages, supports_arabic | int, bool | interface/subtitle languages |
| windows, mac, linux | bool | |
| dev_prior_releases | int | |
| successful | int | target |
| segment | str | K-Means segment (only games with ≥ 100 reviews released by 2023) |

## What is not available

Discount history, sales, revenue and launch-day prices are not in the snapshot, so discount impact is not
analysed. Player counts are limited to SteamSpy's owner ranges and peak concurrent users.
