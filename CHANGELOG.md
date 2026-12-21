# Changelog

## 1.0.0 (2026-12-21)

First tagged release of GameScope: Steam Market Analytics.

- Analysis of 122,940 Steam games: market growth, pricing, genres and concentration of player attention.
- SQLite star schema with bridge tables, 10 named analytical queries and integrity checks.
- K-Means market segmentation (k = 5) with a PCA projection.
- Pre-launch success model (XGBoost, temporal split, leakage check), ROC-AUC 0.909 on 2023 releases.
- Bilingual Streamlit app (Arabic RTL and English, six views), deployed at
  [gamescope-analytics.streamlit.app](https://gamescope-analytics.streamlit.app).
- Price-band filter in the sidebar; price-band hit rates now show 95% Wilson intervals and game counts.
- Power BI build kit (DAX measures, Power Query M, page plan) and CSV export.
- Committed model loads quietly and gives identical scores on Python 3.12 and 3.13+, checked by reference-score tests.
- English and Arabic READMEs with objectives, features, technologies and dataset sections, linked to each other.
- CI: lint, tests, reduced pipeline, Streamlit Cloud install matrix (Python 3.12–3.14) and a weekly live-app check.
