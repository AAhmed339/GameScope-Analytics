# Power BI build kit

**This is a build kit, not a `.pbix` file.** Power BI Desktop (Windows) was not available, so no PBIX is committed.

1. `python scripts/run_pipeline.py`, then `python scripts/export_powerbi.py`. This writes 7 CSVs to `data/processed/powerbi/`: fact_game (122,940 rows), four dimensions and two bridge tables.
2. In Power BI Desktop, use Get data → Text/CSV for each file, or `power_query.m` with a `DataFolder` parameter.
3. Model: `fact_game` is the centre, with `dim_date` and `dim_developer` many-to-one. Genres and categories are many-to-many through the bridge tables (cross-filter Both).
4. Paste in `measures.dax`.

| Page | Visuals |
|---|---|
| Market overview | Games, Success Rate %, Free-to-Play %, Median Price cards; releases by year; Releases YoY % |
| Genres | Success Rate % and Genre Rank by genre; price vs Positive Ratio % scatter |
| Localisation | Arabic Support %; Success Rate with vs without Arabic. These are correlational, not causal (see README). |
| Developers | top developers by Games and Total Reviews |

Slicers: year, genre, free/paid, Arabic support.
