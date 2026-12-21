# GameScope: Steam Market Analytics

[![CI](https://github.com/AAhmed339/GameScope-Analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/AAhmed339/GameScope-Analytics/actions/workflows/ci.yml)
· [العربية](README.ar.md) · [Live demo](https://gamescope-analytics.streamlit.app)

An analysis of 122,940 Steam games covering market growth, pricing, genres, the concentration of player
attention, and market segments. It also builds a model that ranks game concepts by their chance of becoming
a hit, using only information available before launch. The model is evaluated on games released in a later
year than it was trained on.

<!-- media:start -->
**Documentation:** English · [العربية](README.ar.md)

![Demo of the app](assets/demo/gamescope-demo.gif)

Full 1080p walkthrough (MP4): [assets/demo/gamescope-demo.mp4](assets/demo/gamescope-demo.mp4)

**Live app:** [gamescope-analytics.streamlit.app](https://gamescope-analytics.streamlit.app) (Streamlit Community Cloud, no sign-in needed). The free tier sleeps after a period without visits; the first load then takes up to a minute.
<!-- media:end -->

## Business problem

A small publisher or investor screens hundreds of pitches a year and can back only a few. They need to know:

1. How crowded the market is and where attention goes.
2. How price, genre and studio experience relate to outcomes.
3. Whether launch-time information can rank concepts better than chance, and how far that can be trusted.

**Definition of success (hit):** at least **500 user reviews** and at least **75% positive**. 500 reviews is
roughly 15k–30k copies under the common reviews-to-sales heuristic, and 75% is the floor of Steam's
"Mostly Positive" band. The rule lives in `config.py` and is enforced by a SQL integrity check.

## Objectives

- Measure market growth, crowding and how unevenly player attention is spread.
- Quantify how price, genre, localisation and studio experience relate to outcomes, with uncertainty.
- Group established games into behavioural segments that a publisher can act on.
- Rank unreleased concepts by their chance of becoming a hit, using launch-time information only, and state
  how far that ranking can be trusted.

## Main features

- Bilingual Streamlit app (Arabic RTL and English) with six views and filters for release year, genre and price band.
- Pricing analysis: hit rate by price band with 95% Wilson intervals, rating distribution by band, statistical tests.
- K-Means segmentation with data-generated segment names and a PCA projection.
- Success estimator: concept form, score, percentile among 2023 releases and a price what-if curve.
- SQLite star schema with 10 analytical SQL queries and integrity checks.
- Power BI build kit (DAX measures, Power Query M, page plan) and CSV export.

## Technologies

Python 3.12 · pandas · NumPy · SciPy · scikit-learn · XGBoost · SQLite · Streamlit · Plotly · Matplotlib ·
pytest · ruff · GitHub Actions · Power BI (DAX, Power Query M)

## Dataset

[Steam Games Dataset](https://huggingface.co/datasets/FronkonGames/steam-games-dataset) by Fronkon Games
(MIT), collected from the Steam Store API and SteamSpy. 124,146 games and 41 columns, releases up to early 2026;
122,940 games remain after cleaning. Source, quality checks and the data dictionary are in
[data/README.md](data/README.md).

## Results

### Market

| Finding | Evidence |
|---|---|
| Releases are accelerating | 10,969 games in 2021 → 24,861 in 2025 (`releases_by_year`) |
| Attention is extremely concentrated | Top 1% of games hold **80%** of all reviews; top 10% hold 98% |
| Most games are invisible | 33% have no reviews at all; only 6.5% meet the hit definition |
| Free-to-play share is rising | 15.6% of 2018 releases → 25.7% of 2025 releases |
| Hit rate peaks at \$20–40 | Free 3.6%, <\$5 5.6%, \$5–10 9.5%, \$10–20 13.2%, \$20–40 **18.8%**, \$40+ 4.9% |
| Experience helps, with diminishing returns | Hit rate: debut 5.9%, 1–2 prior games 9.0%, 3–5 prior 10.4%, 6+ prior 7.1% |
| Arabic localisation co-occurs with success | 10.1% hit rate vs 6.3% (2018–2023), but those games support 47 languages on average, so this is confounded |

Statistical tests (`reports/metrics.json`) put these in proportion. Price explains little of the variation in
ratings (Kruskal-Wallis ε² = 0.016). Price × success has Cramér's V of 0.13. Free games are rated slightly
lower than paid ones (median 79% vs 82%, rank-biserial −0.12). Language count correlates with review volume
(Spearman ρ = 0.28).

> Hit rate falls for recent cohorts (27% for 2014 releases vs 4.7% for 2023). Older games have had longer
> to gather reviews, and unsuccessful old games are more likely to have been delisted. Trend charts in the
> app carry this caveat.

### Segments (K-Means, k = 5)

Clustered on 19,246 established games (≥ 100 reviews, released by 2023) using five behavioural features:
review volume, positive share, price, median playtime and language count. k was chosen by silhouette (0.22).
Adding five PCA components of the genre mix lowered the silhouette to 0.11, because genre explains little of
how a game performs, so genres are left out of the clustering.

| Segment | Games | Median reviews | Median positive | Median price | Hit rate |
|---|---|---|---|---|---|
| Breakout hits | 2,982 | 9,738 | 88.8% | \$5.99 | 87.6% |
| Well-rated mid-market | 5,331 | 456 | 86.1% | \$4.19 | 42.5% |
| Mid-market | 4,594 | 547 | 80.6% | \$2.99 | 36.9% |
| Short sessions | 3,367 | 168 | 84.5% | \$1.01 | 9.7% |
| Poorly received | 2,972 | 262 | 55.6% | \$0.99 | 0.1% |

Segment names are generated from the data (`segmentation.name_segments`): a trait label goes only to the
segment that is the extreme on that trait.

### Pre-launch success model

**Temporal split.** Train on 2014–2021 (47,891 games), validate on 2022 (12,190), test on 2023 (14,493).
Base hit rate in 2023 is 4.7%. Hyperparameters are tuned on 2022 (`PredefinedSplit`), the threshold is
set on 2022, and the model is then refit on 2014–2022.

**Features:** 66 pre-launch fields, covering price, platforms, age rating, release month, supported and
audio languages, store-page media, achievements, the studio's prior releases, self-publishing, and
multi-hot genres and Steam features. Excluded because they are observed after launch: reviews, owners,
concurrent players, playtime, Metacritic, DLC and user tags.

| Model (2023 test set) | ROC-AUC | PR-AUC | Precision@100 | Precision@500 | F1 |
|---|---|---|---|---|---|
| Baseline (prior) | 0.500 | 0.047 | 0.04 | 0.05 | – |
| Logistic Regression | 0.878 | 0.326 | 0.49 | 0.42 | 0.396 |
| Logistic Regression + PCA | 0.861 | 0.300 | 0.48 | 0.39 | 0.376 |
| Random Forest | 0.897 | 0.413 | 0.67 | 0.50 | 0.449 |
| **XGBoost (selected)** | **0.909** | **0.439** | **0.70** | **0.52** | **0.475** |
| XGBoost, strict features (leakage check) | 0.888 | 0.372 | 0.61 | 0.48 | 0.432 |

**Leakage check.** The dataset is a snapshot, so store-page fields such as languages, achievements,
screenshots and description length are today's values, not launch values. Successful games often add
localisations after release. Dropping these fields costs 0.021 ROC-AUC and 0.067 PR-AUC. The *strict* row
is therefore the conservative estimate of real pre-launch skill. Even so, 61 of its top 100 scored 2023
games were hits, roughly 13 times the base rate.

**PCA.** Compressing the features with PCA lowered PR-AUC for logistic regression (0.326 → 0.300). The
sparse genre and feature indicators carry signal that variance-based compression discards.

**Interpretation.** Permutation importance on 2023 ranks language count, achievements, number of Steam
features, Trading Cards, price and Steam Cloud highest. In practice, the "investment in polish and reach"
signals matter most, and they are also the snapshot-sensitive ones. Scores rank concepts; they are not
calibrated probabilities, because training was class-weighted.

### Recommendations

- **Screening:** use the score to rank pitches, then review the top of the list. Precision@100 of 0.61–0.70
  against a 4.7% base rate makes the shortlist roughly 13–15 times richer in hits.
- **Pricing:** the \$10–40 range has the highest hit rates. Above \$40, outcomes and ratings drop sharply
  on Steam's indie-heavy catalogue.
- **Localisation:** language breadth is the strongest correlate of success. Plan localisation as part of
  launch scope, but expect part of this association to be reverse causation.
- **Treat debut titles as high variance:** 69,585 debut releases have a 5.9% hit rate.

## Architecture

```mermaid
flowchart LR
    A[Hugging Face parquet<br/>124k games] --> B[data.py<br/>validate · clean · derive]
    B --> C[(SQLite star schema<br/>fact_game + bridges)]
    C --> D[03_analysis.sql<br/>CTEs · window functions]
    B --> E[stats.py]
    B --> F[segmentation.py<br/>K-Means · PCA]
    B --> G[features.py → modeling.py<br/>temporal split · 5 models]
    D & E & F & G --> H[reports/metrics.json + figures]
    G --> I[(success_model.joblib)]
    H & I --> J[Streamlit app]
```

**SQL.** `fact_game` (one row per app) with `dim_date`, `dim_developer`, `dim_genre`, `dim_category`, and
bridge tables for the many-to-many genre and category links. `03_analysis.sql` holds 10 named queries using
CTEs, `LAG`, running `SUM() OVER`, `NTILE`, `DENSE_RANK`, `ROW_NUMBER` and `RANK`, plus integrity checks
that must return zero.

## Dashboard

A dark-theme Streamlit app with six views, in Arabic (RTL) and English:

| View | Content |
|---|---|
| Market | KPIs, release and free-to-play trends, hit-rate trend with survivorship caveat |
| Genres & pricing | Genre hit rates with Wilson CIs, price-band hit rates with Wilson CIs, rating distributions, statistical tests |
| Segments | Segment profiles, review × rating scatter, PCA projection |
| Success estimator | Concept form → score, percentile among 2023 releases, price what-if curve, input validation |
| Game explorer | Search by title or developer, sort by reviews, Wilson rating, price, date |
| Method | Model comparison, data source, permutation importance |

Year and genre filters in the sidebar apply across views.

<!-- gallery:start -->
## Screenshots

Real captures of the running app at 1920 px width, taken with Playwright.

### English interface

<table>
<tr><td width="50%"><img src="assets/screenshots/en/01_market.png" alt="Market overview: releases, prices, review outcomes"><br><sub>Market overview: releases, prices, review outcomes</sub></td><td width="50%"><img src="assets/screenshots/en/01_market_filtered.png" alt="Market view filtered by genre"><br><sub>Market view filtered by genre</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/en/02_genres_pricing.png" alt="Genres and pricing"><br><sub>Genres and pricing</sub></td><td width="50%"><img src="assets/screenshots/en/03_segments.png" alt="K-Means market segments"><br><sub>K-Means market segments</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/en/04_success_estimator.png" alt="Pre-launch success estimator"><br><sub>Pre-launch success estimator</sub></td><td width="50%"><img src="assets/screenshots/en/04_success_estimator_result.png" alt="Estimator result for a game concept"><br><sub>Estimator result for a game concept</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/en/05_explorer.png" alt="Game explorer"><br><sub>Game explorer</sub></td><td width="50%"><img src="assets/screenshots/en/05_explorer_search.png" alt="Explorer search"><br><sub>Explorer search</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/en/06_method.png" alt="Method and model card"><br><sub>Method and model card</sub></td><td></td></tr>
</table>

### Arabic interface (RTL)

<table>
<tr><td width="50%"><img src="assets/screenshots/ar/01_market.png" alt="Market overview: releases, prices, review outcomes"><br><sub>Market overview: releases, prices, review outcomes</sub></td><td width="50%"><img src="assets/screenshots/ar/01_market_filtered.png" alt="Market view filtered by genre"><br><sub>Market view filtered by genre</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/ar/02_genres_pricing.png" alt="Genres and pricing"><br><sub>Genres and pricing</sub></td><td width="50%"><img src="assets/screenshots/ar/03_segments.png" alt="K-Means market segments"><br><sub>K-Means market segments</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/ar/04_success_estimator.png" alt="Pre-launch success estimator"><br><sub>Pre-launch success estimator</sub></td><td width="50%"><img src="assets/screenshots/ar/04_success_estimator_result.png" alt="Estimator result for a game concept"><br><sub>Estimator result for a game concept</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/ar/05_explorer.png" alt="Game explorer"><br><sub>Game explorer</sub></td><td width="50%"><img src="assets/screenshots/ar/05_explorer_search.png" alt="Explorer search"><br><sub>Explorer search</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/ar/06_method.png" alt="Method and model card"><br><sub>Method and model card</sub></td><td></td></tr>
</table>

<p><img src="assets/screenshots/ar/mobile_home.png" width="260" alt="Mobile"><br><sub>Mobile view (Arabic)</sub></p>

<!-- gallery:end -->

## Installation and usage

```bash
git clone https://github.com/AAhmed339/GameScope-Analytics.git && cd GameScope-Analytics
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/run_pipeline.py        # downloads ~190 MB, ~3 min after download
streamlit run app/streamlit_app.py
```

The cleaned data, model and metrics are committed, so the app runs without the pipeline.

## Testing

`pytest` runs 23 tests, and `ruff check .` lints the code.

- **Cleaning:** rules, the success rule and the Wilson bound.
- **Leakage guards:** strictly-earlier prior releases, no post-launch columns in the feature matrix, temporal split ordering.
- **SQL:** every query runs, integrity checks return zero, KPIs match pandas.
- **Metrics and segments:** precision@K and segment naming.
- **Predictor and app:** predictor validation, and an end-to-end run of every app view in both languages.
- **Model compatibility:** fixed reference scores for the committed model on Python 3.12 and on 3.13+.

CI runs lint, the unit tests, a reduced pipeline and the integration tests. A second workflow mimics Streamlit
Community Cloud on Python 3.12, 3.13 and 3.14, and a weekly workflow checks that the live app responds.

## Power BI

`dashboards/powerbi/` is a **build kit, not a PBIX**: DAX measures, Power Query M and a page plan. Export the CSVs with `python scripts/export_powerbi.py`. The
report itself has not been built or tested here, because Power BI Desktop runs only on Windows.

## Deployment

Live on Streamlit Community Cloud: [gamescope-analytics.streamlit.app](https://gamescope-analytics.streamlit.app).
The entry point is `app/streamlit_app.py`. The cleaned data and the models are committed, so the app starts
without downloading the raw data. The model was trained on the Python 3.12 pins; on Python 3.13+ newer
scikit-learn and XGBoost wheels load it and give identical scores (checked by `tests/test_model_compat.py`).
The free tier sleeps after inactivity, so the first load can take up to a minute.

## Limitations

- **Snapshot data:** prices are current prices, not launch prices, there is no discount history, and some
  store fields change after launch (quantified by the strict model).
- **Reviews are a proxy:** they stand in for sales, and the reviews-to-sales ratio varies by genre and price.
- **Survivorship bias:** delisted games are absent.
- **Correlational model:** it describes what hits looked like and does not establish what causes success.
- **Uncalibrated scores:** class weighting means the scores rank games rather than estimate probabilities.

## Future improvements

- Launch-time snapshots, from the Wayback Machine or SteamDB history, to remove the snapshot effect
- Isotonic calibration on the validation year
- Text features from store descriptions
- Discount-event analysis with price-history data

## License and author

Code: MIT. Data: Fronkon Games Steam Games Dataset (MIT); game metadata belongs to publishers and Valve.

**Ahmed Aljabri** · Data Analytics | Business Intelligence | Artificial Intelligence
[GitHub](https://github.com/AAhmed339) · [Portfolio](https://aahmed339.github.io)

