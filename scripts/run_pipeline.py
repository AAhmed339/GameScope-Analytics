"""End-to-end pipeline: download, clean, SQL, statistics, segmentation, success model, figures.

    python scripts/run_pipeline.py [--fast]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.inspection import permutation_importance  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gamescope import __version__, database, modeling, segmentation, stats  # noqa: E402
from gamescope import data as d  # noqa: E402
from gamescope.config import (  # noqa: E402
    MODEL_YEARS,
    PATHS,
    RANDOM_STATE,
    SUCCESS_MIN_POSITIVE,
    SUCCESS_MIN_REVIEWS,
    TOP_CATEGORIES,
    TOP_GENRES,
)
from gamescope.features import SNAPSHOT_SENSITIVE, build_matrix, top_values  # noqa: E402
from gamescope.logging_utils import get_logger  # noqa: E402

log = get_logger("pipeline")
INK, TEAL, AMBER, GREY = "#14161F", "#1F8A8A", "#D9A441", "#8C93A3"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10,
                     "axes.edgecolor": "#C8CCD4", "axes.grid": True, "grid.color": "#ECEEF2"})

APP_COLUMNS = [
    "app_id", "name", "release_date", "release_year", "price", "price_band", "is_free", "genres", "categories",
    "primary_genre", "developer", "publisher", "positive", "negative", "reviews_total", "positive_ratio",
    "rating_lower_bound", "owners_low", "owners_high", "peak_ccu", "median_playtime_forever", "metacritic_score",
    "n_languages", "supports_arabic", "windows", "mac", "linux", "dev_prior_releases", "successful", "segment",
    "pc1", "pc2",
]


def _save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(PATHS.figures / name, dpi=150)
    plt.close(fig)


def market_figures(games: pd.DataFrame, yearly: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 4))
    y = yearly[yearly["year"].between(2010, 2025)]
    ax.bar(y["year"], y["releases"], color=INK)
    ax2 = ax.twinx()
    ax2.plot(y["year"], y["free_share"], color=AMBER, marker="o", lw=2)
    ax2.set_ylabel("Free-to-play share", color=AMBER)
    ax2.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    ax2.grid(False)
    ax.set(title="Steam releases per year", ylabel="Games released")
    _save(fig, "market_releases_by_year.png")

    fig, ax = plt.subplots(figsize=(7, 4))
    rated = games[games["reviews_total"] >= 50]
    order = ["Free", "<$5", "$5-10", "$10-20", "$20-40", "$40+"]
    data = [rated.loc[rated["price_band"] == b, "positive_ratio"] for b in order]
    ax.boxplot(data, tick_labels=order, showfliers=False, patch_artist=True,
               boxprops=dict(facecolor="#D7EDED", color=TEAL), medianprops=dict(color=INK, lw=2))
    ax.set(title="Positive review share by price band (games with ≥ 50 reviews)", ylabel="Positive share")
    _save(fig, "price_vs_rating.png")

    fig, ax = plt.subplots(figsize=(7, 4))
    reviews = np.sort(games["reviews_total"].to_numpy())[::-1]
    share = np.cumsum(reviews) / reviews.sum()
    x = np.arange(1, len(reviews) + 1) / len(reviews)
    ax.plot(x, share, color=TEAL, lw=2)
    ax.set_xscale("log")
    ax.set(title="Concentration of player attention", xlabel="Top share of games (log scale)",
           ylabel="Share of all reviews")
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    _save(fig, "attention_concentration.png")


def main(fast: bool = False) -> dict:
    t0 = time.time()
    for p in (PATHS.games.parent, PATHS.model.parent, PATHS.figures):
        p.mkdir(parents=True, exist_ok=True)

    raw = d.load_raw(d.download_raw())
    quality = d.quality_report(raw)
    games = d.clean(raw)
    quality["rows_after_cleaning"] = int(len(games))
    del raw

    database.build_database(games)
    sql = {n: database.run_query(q).to_dict(orient="records") for n, q in database.load_named_queries().items()}

    # ---- statistics --------------------------------------------------------
    rated = games[games["reviews_total"] >= 50]
    paid = games[~games["is_free"]]
    tests = [
        stats.kruskal_by_group(rated, "positive_ratio", "price_band"),
        stats.mann_whitney(rated.loc[rated["is_free"], "positive_ratio"],
                           rated.loc[~rated["is_free"], "positive_ratio"],
                           "positive share: free vs paid (≥50 reviews)"),
        stats.spearman(paid.assign(log_reviews=np.log1p(paid["reviews_total"])), "price", "log_reviews"),
        stats.spearman(rated, "price", "positive_ratio"),
        stats.spearman(games, "n_languages", "reviews_total"),
        stats.spearman(rated, "median_playtime_forever", "positive_ratio"),
        stats.chi_square(games[games["release_year"].between(*MODEL_YEARS)], "price_band", "successful"),
    ]
    genre_rates = []
    window = games[games["release_year"].between(*MODEL_YEARS)]
    for genre in top_values(window["genres"], 15):
        mask = window["genres"].map(lambda g, genre=genre: genre in g)
        n, k = int(mask.sum()), int(window.loc[mask, "successful"].sum())
        lo, hi = stats.wilson_ci(k, n)
        genre_rates.append({"genre": genre, "games": n, "hits": k, "hit_rate": k / n, "ci_low": lo, "ci_high": hi})

    # ---- segmentation -----------------------------------------------------
    established = games[(games["reviews_total"] >= 100) & (games["release_year"] <= MODEL_YEARS[1])]
    genres_vocab = top_values(established["genres"], TOP_GENRES)
    seg_model = segmentation.fit_segments(established, genres_vocab)
    labels = segmentation.assign(established, seg_model)
    seg_summary = segmentation.describe(established, labels)
    seg_names = segmentation.name_segments(seg_summary)
    seg_summary["name"] = seg_summary["segment"].map(seg_names)
    games["segment"] = pd.Series(labels, index=established.index).map(seg_names)
    coords = segmentation.project(established, seg_model)
    games.loc[established.index, "pc1"] = coords[:, 0].round(4)
    games.loc[established.index, "pc2"] = coords[:, 1].round(4)
    joblib.dump({"model": seg_model, "names": seg_names}, PATHS.segments, compress=3)

    # ---- success model -----------------------------------------------------
    model_frame = games[games["release_year"].between(*MODEL_YEARS)]
    train_part = model_frame[model_frame["release_year"] <= 2021]
    vocab_genres = top_values(train_part["genres"], TOP_GENRES)  # vocabulary from training years only
    vocab_categories = top_values(train_part["categories"], TOP_CATEGORIES)
    X = build_matrix(model_frame, vocab_genres, vocab_categories)
    y = model_frame["successful"]
    split = modeling.temporal_split(X, y, model_frame["release_year"])
    spw = float((split.y_train == 0).sum() / max(split.y_train.sum(), 1))

    results, fitted = {}, {}
    for name, (pipe, space, n_iter) in modeling.candidates(X.shape[1], spw).items():
        if fast and n_iter:
            n_iter = 2
        # Threshold: tune on 2022 with a model fit on <=2021, then refit on <=2022.
        if space:
            probe, params, val_score = modeling.tune(pipe, space, n_iter, split)
            probe_tr = probe.set_params(**params).fit(split.X_train, split.y_train)
            threshold = modeling.threshold_for_f1(split.y_valid, probe_tr.predict_proba(split.X_valid)[:, 1])
            final = probe_tr.fit(pd.concat([split.X_train, split.X_valid]), pd.concat([split.y_train, split.y_valid]))
        else:
            final, params, val_score = modeling.tune(pipe, space, n_iter, split)
            threshold = 0.5
        proba = final.predict_proba(split.X_test)[:, 1]
        m = modeling.evaluate(split.y_test, proba, threshold)
        m.update(validation_pr_auc=val_score, best_params=params)
        results[name], fitted[name] = m, (final, threshold, proba)
        log.info("%s: test ROC-AUC %.4f PR-AUC %.4f P@100 %.2f", name, m["roc_auc"], m["pr_auc"],
                 m["precision_at_100"])

    # Leakage sensitivity: refit the tuned XGBoost without snapshot-sensitive fields.
    strict_cols = [c for c in X.columns if c not in SNAPSHOT_SENSITIVE]
    xgb_params = results["XGBoost"]["best_params"]
    strict_pipe = modeling.candidates(len(strict_cols), spw)["XGBoost"][0].set_params(**xgb_params)
    strict_pipe.fit(split.X_train[strict_cols], split.y_train)
    strict_thr = modeling.threshold_for_f1(split.y_valid, strict_pipe.predict_proba(split.X_valid[strict_cols])[:, 1])
    strict_pipe.fit(pd.concat([split.X_train, split.X_valid])[strict_cols], pd.concat([split.y_train, split.y_valid]))
    strict_proba = strict_pipe.predict_proba(split.X_test[strict_cols])[:, 1]
    strict_metrics = modeling.evaluate(split.y_test, strict_proba, strict_thr)
    strict_metrics["features"] = strict_cols
    log.info("XGBoost strict: test ROC-AUC %.4f PR-AUC %.4f", strict_metrics["roc_auc"], strict_metrics["pr_auc"])

    selectable = [k for k in results if not k.startswith("Baseline")]
    best = max(selectable, key=lambda k: results[k]["validation_pr_auc"])
    best_pipe, best_threshold, best_proba = fitted[best]
    imp = permutation_importance(best_pipe, split.X_test, split.y_test, scoring="average_precision",
                                 n_repeats=3 if fast else 5, random_state=RANDOM_STATE, n_jobs=1)
    importance = (pd.DataFrame({"feature": X.columns, "importance": imp.importances_mean, "std": imp.importances_std})
                  .sort_values("importance", ascending=False).head(15))

    joblib.dump({"pipeline": best_pipe, "threshold": best_threshold, "genres": vocab_genres,
                 "categories": vocab_categories, "columns": X.columns.tolist(), "model_name": best,
                 "version": __version__}, PATHS.model, compress=3)

    # ---- figures -----------------------------------------------------------
    yearly = pd.DataFrame(sql["releases_by_year"])
    market_figures(games, yearly)
    fig, ax = plt.subplots(figsize=(7, 5))
    imp_plot = importance.iloc[::-1]
    ax.barh(imp_plot["feature"], imp_plot["importance"], xerr=imp_plot["std"], color=TEAL)
    ax.set(title=f"Permutation importance on 2023 releases ({best})", xlabel="Drop in PR-AUC")
    _save(fig, "model_importance.png")

    fig, ax = plt.subplots(figsize=(6.5, 4))
    ks = list(seg_model.silhouette_by_k)
    ax.plot(ks, [seg_model.silhouette_by_k[k] for k in ks], marker="o", color=INK)
    ax.set(title="Choosing k for K-Means", xlabel="k", ylabel="Silhouette score (8k sample)")
    _save(fig, "segments_silhouette.png")

    # ---- outputs -----------------------------------------------------------
    out = games[APP_COLUMNS].copy()
    out["genres"] = out["genres"].str.join("|")
    out["categories"] = out["categories"].str.join("|")
    out["release_date"] = out["release_date"].dt.date
    out.to_csv(PATHS.games, index=False, compression="gzip")

    report = {
        "version": __version__, "fast_mode": fast, "random_state": RANDOM_STATE,
        "success_definition": {"min_reviews": SUCCESS_MIN_REVIEWS, "min_positive_ratio": SUCCESS_MIN_POSITIVE},
        "data_quality": quality,
        "sql_results": sql,
        "hypothesis_tests": tests,
        "genre_hit_rates": genre_rates,
        "segmentation": {
            "games": int(len(established)), "silhouette_by_k": seg_model.silhouette_by_k,
            "chosen_k": int(seg_model.kmeans.n_clusters),
            "silhouette_with_genre_pca": seg_model.silhouette_with_genre_pca,
            "projection_explained_variance": seg_model.projection_explained_variance,
            "summary": seg_summary.to_dict(orient="records"),
        },
        "model": {
            "split": {"train": f"{MODEL_YEARS[0]}-2021", "validation": "2022", "test": "2023",
                      "train_rows": len(split.X_train), "validation_rows": len(split.X_valid),
                      "test_rows": len(split.X_test), "n_features": int(X.shape[1])},
            "results": results, "selected": best,
            "strict_xgboost": strict_metrics,
            "test_score_quantiles": np.quantile(best_proba, np.linspace(0, 1, 101)).round(6).tolist(),
            "permutation_importance": importance.to_dict(orient="records"),
        },
        "runtime_seconds": round(time.time() - t0, 1),
    }
    PATHS.metrics.write_text(json.dumps(report, indent=2, default=str))
    log.info("Done in %.0fs; selected %s", report["runtime_seconds"], best)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true")
    main(ap.parse_args().fast)
