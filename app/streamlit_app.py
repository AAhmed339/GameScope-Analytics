"""GameScope dashboard. Run: streamlit run app/streamlit_app.py"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "app"))

from i18n import T  # noqa: E402

from gamescope.config import PATHS, SUCCESS_MIN_POSITIVE, SUCCESS_MIN_REVIEWS  # noqa: E402
from gamescope.predict import GameConcept, InvalidGameError, load, predict, price_curve  # noqa: E402
from gamescope.stats import wilson_ci  # noqa: E402

TEAL, AMBER, INK, PANEL, MUTED, CORAL = "#2BB3B1", "#D9A441", "#12141C", "#1B1E29", "#8C93A3", "#E0685A"
PRICE_BANDS = ["Free", "<$5", "$5-10", "$10-20", "$20-40", "$40+"]
SEG_COLOURS = ["#2BB3B1", "#D9A441", "#7C8CF8", "#E0685A", "#8BC34A", "#C57BDB", "#5FB0E5", "#B0B7C3"]

st.set_page_config(page_title="GameScope · Steam analytics", page_icon="▲", layout="wide")


@st.cache_data(show_spinner=False)
def games() -> pd.DataFrame:
    df = pd.read_csv(PATHS.games, parse_dates=["release_date"], low_memory=False)
    for col in ("genres", "categories"):
        df[col] = df[col].fillna("").str.split("|").map(lambda v: [x for x in v if x])
    return df


@st.cache_data(show_spinner=False)
def metrics() -> dict:
    return json.loads(PATHS.metrics.read_text())


@st.cache_resource(show_spinner=False)
def artifact() -> dict:
    return load()


def css(rtl: bool) -> None:
    d, a = ("rtl", "right") if rtl else ("ltr", "left")
    st.markdown(f"""
<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700&family=Inter:wght@400;500;700&display=swap" rel="stylesheet">
<style>
html, body, [class*="css"] {{ font-family: 'Inter', 'Tajawal', system-ui, sans-serif; }}
[data-testid="stMainBlockContainer"] {{ direction: {d}; text-align: {a}; max-width: 1320px; padding-top: 3.2rem; }}
[data-testid="stSlider"], .stPlotlyChart, [data-testid="stDataFrame"] {{ direction: ltr; }}
section[data-testid="stSidebar"] > div {{ direction: {d}; text-align: {a}; }}
.gs-bar {{ display:flex; align-items:baseline; gap:.9rem; margin-bottom:.4rem; }}
.gs-logo {{ font-weight:700; font-size:1.7rem; letter-spacing:.06em; color:#E6E8EE; }}
.gs-logo span {{ color:{TEAL}; }}
.gs-tag {{ color:{MUTED}; font-size:.9rem; }}
.gs-kpis {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:.6rem; margin:.6rem 0 1rem; }}
.gs-kpi {{ background:{PANEL}; border:1px solid #262A38; border-radius:6px; padding:.75rem .9rem; }}
.gs-kpi .l {{ color:{MUTED}; font-size:.78rem; text-transform:uppercase; letter-spacing:.04em; }}
.gs-kpi .v {{ font-size:1.45rem; font-weight:700; color:#F1F2F6; margin-top:.15rem; }}
.gs-kpi.accent .v {{ color:{AMBER}; }}
.gs-note {{ color:{MUTED}; font-size:.85rem; }}
.gs-callout {{ border:1px solid #3A3220; background:#1F1B12; color:#E9D6A8; border-radius:6px; padding:.6rem .85rem;
              font-size:.88rem; margin:.4rem 0 .8rem; }}
div[data-testid="stMainBlockContainer"] div[role="radiogroup"]:first-of-type {{ gap: .3rem; flex-wrap: wrap; }}
div[data-testid="stMainBlockContainer"] div[role="radiogroup"] > label {{
    background:{PANEL}; border:1px solid #262A38; border-radius:4px; padding:.35rem .8rem; margin:0; }}
div[data-testid="stMainBlockContainer"] div[role="radiogroup"] > label:has(input:checked) {{
    border-color:{TEAL}; background:#173233; }}
div[data-testid="stMainBlockContainer"] div[role="radiogroup"] > label > div:first-child {{ display:none; }}
.gs-big {{ font-size:2.6rem; font-weight:700; color:{TEAL}; line-height:1.1; }}
</style>""", unsafe_allow_html=True)


def kpi_row(items: list[tuple[str, str, bool]]) -> None:
    cells = "".join(f"<div class='gs-kpi{' accent' if acc else ''}'><div class='l'>{lab}</div>"
                    f"<div class='v'>{val}</div></div>" for lab, val, acc in items)
    st.markdown(f"<div class='gs-kpis'>{cells}</div>", unsafe_allow_html=True)


def fig_style(fig: go.Figure, h: int = 360) -> go.Figure:
    fig.update_layout(height=h, margin=dict(l=56, r=56, t=48, b=36), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#D5D8E0", size=12),
                      title_font=dict(size=14), legend=dict(orientation="h", y=-0.18), uniformtext=dict(minsize=9, mode="show"))
    fig.update_xaxes(gridcolor="#262A38", zerolinecolor="#262A38")
    fig.update_yaxes(gridcolor="#262A38", zerolinecolor="#262A38", automargin=True)
    return fig


def show(fig: go.Figure, h: int = 360, container=st) -> None:
    container.plotly_chart(fig_style(fig, h), use_container_width=True, theme=None)


def filters(t: dict, df: pd.DataFrame) -> pd.DataFrame:
    lo, hi = int(df["release_year"].min()), int(df["release_year"].max())
    years = st.sidebar.slider(t["years"], max(lo, 2006), hi, (2014, 2025))
    all_genres = sorted({g for gs in df["genres"] for g in gs})
    chosen = st.sidebar.multiselect(t["genre_filter"], all_genres, placeholder=t["any"])
    bands = st.sidebar.multiselect(t["price_filter"], PRICE_BANDS, placeholder=t["any"])
    out = df[df["release_year"].between(*years)]
    if bands:
        out = out[out["price_band"].isin(bands)]
    if chosen:
        out = out[out["genres"].map(lambda g: any(c in g for c in chosen))]
    return out


def market(t: dict, df: pd.DataFrame, m: dict) -> None:
    if df.empty:
        st.info(t["no_rows"])
        return
    paid = df.loc[~df["is_free"], "price"]
    reviews = np.sort(df["reviews_total"].to_numpy())[::-1]
    top1 = reviews[: max(1, len(reviews) // 100)].sum() / max(reviews.sum(), 1)
    kpi_row([
        (t["k_games"], f"{len(df):,}", False),
        (t["k_hit"], f"{df['successful'].mean():.1%}", True),
        (t["k_free"], f"{df['is_free'].mean():.1%}", False),
        (t["k_price"], f"${paid.median():.2f}" if len(paid) else "–", False),
        (t["k_noreview"], f"{(df['reviews_total'] == 0).mean():.1%}", False),
        (t["k_top1"], f"{top1:.0%}", True),
    ])
    st.markdown(f"<p class='gs-note'>{t['hit_def'].format(r=SUCCESS_MIN_REVIEWS, p=SUCCESS_MIN_POSITIVE)}</p>",
                unsafe_allow_html=True)
    yearly = df.groupby("release_year").agg(releases=("app_id", "size"), free=("is_free", "mean"),
                                            hit=("successful", "mean")).reset_index()
    c1, c2 = st.columns(2)
    fig = go.Figure()
    fig.add_bar(x=yearly["release_year"], y=yearly["releases"], name=t["releases_year"], marker_color=TEAL)
    fig.add_scatter(x=yearly["release_year"], y=yearly["free"], name=t["free_share"], yaxis="y2",
                    line=dict(color=AMBER, width=3))
    fig.update_layout(title=t["releases_year"], yaxis2=dict(overlaying="y", side="right", tickformat=".0%",
                                                           showgrid=False))
    show(fig, container=c1)
    fig = px.line(yearly, x="release_year", y="hit", markers=True, title=t["hit_trend"])
    fig.update_traces(line_color=AMBER, line_width=3)
    fig.update_yaxes(tickformat=".0%", title=None)
    fig.update_xaxes(title=None)
    show(fig, container=c2)
    c2.markdown(f"<p class='gs-note'>{t['hit_trend_note']}</p>", unsafe_allow_html=True)


def genres_pricing(t: dict, df: pd.DataFrame, m: dict) -> None:
    rates = pd.DataFrame(m["genre_hit_rates"]).sort_values("hit_rate")
    fig = go.Figure(go.Bar(x=rates["hit_rate"], y=rates["genre"], orientation="h", marker_color=TEAL,
                           error_x=dict(type="data", symmetric=False, array=rates["ci_high"] - rates["hit_rate"],
                                        arrayminus=rates["hit_rate"] - rates["ci_low"], color=MUTED),
                           customdata=rates["games"], hovertemplate="%{y}: %{x:.1%} (n=%{customdata:,})"))
    fig.update_layout(title=t["genre_rates"])
    fig.update_xaxes(tickformat=".0%")
    c1, c2 = st.columns([1.1, 1])
    show(fig, 460, c1)
    if not df.empty:
        bands = PRICE_BANDS
        g = (df.groupby("price_band").agg(games=("app_id", "size"), hits=("successful", "sum"))
             .reindex(bands).dropna())
        g["hit"] = g["hits"] / g["games"]
        ci = np.array([wilson_ci(int(h), int(n)) for h, n in zip(g["hits"], g["games"])]).reshape(-1, 2)
        fig = go.Figure()
        fig.add_bar(x=g.index, y=g["hit"], marker_color=AMBER, customdata=g["games"], name=t["k_hit"],
                    text=[f"n={int(n):,}" for n in g["games"]], textposition="inside", insidetextanchor="start",
                    textfont=dict(color=INK, size=11), textangle=0,
                    error_y=dict(type="data", symmetric=False, array=ci[:, 1] - g["hit"],
                                 arrayminus=g["hit"] - ci[:, 0], color=MUTED),
                    hovertemplate="%{x}: %{y:.1%} (n=%{customdata:,})")
        fig.update_layout(title=t["price_bands"])
        fig.update_yaxes(tickformat=".0%")
        show(fig, 260, c2)
        c2.markdown(f"<p class='gs-note'>{t['price_ci_note']}</p>", unsafe_allow_html=True)
        rated = df[df["reviews_total"] >= 50]
        fig = px.box(rated, x="price_band", y="positive_ratio", category_orders={"price_band": bands},
                     points=False, title=t["price_rating"])
        fig.update_traces(marker_color=TEAL, line_color=TEAL)
        fig.update_yaxes(tickformat=".0%", title=None)
        fig.update_xaxes(title=None)
        show(fig, 240, c2)
    st.subheader(t["tests"])
    st.markdown(f"<p class='gs-note'>{t['tests_note']}</p>", unsafe_allow_html=True)
    rows = []
    for r in m["hypothesis_tests"]:
        effect = next((k for k in ("epsilon_squared", "rank_biserial", "rho", "cramers_v") if k in r), None)
        rows.append({"test": r["test"], "what": r.get("comparison") or r.get("variables") or
                     f"{r.get('value', r.get('x'))} ~ {r.get('group', r.get('y'))}",
                     "effect": effect, "value": round(r[effect], 3), "p": f"{r['p_value']:.1e}"})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


def segments(t: dict, df: pd.DataFrame, m: dict) -> None:
    seg = m["segmentation"]
    sil = seg["silhouette_by_k"][str(seg["chosen_k"])]
    intro = t["seg_intro"].format(n=seg["games"], k=seg["chosen_k"], sil=sil, alt=seg["silhouette_with_genre_pca"])
    st.markdown(f"<p class='gs-note'>{intro}</p>",
                unsafe_allow_html=True)
    summary = pd.DataFrame(seg["summary"])
    show_cols = ["name", "games", "median_reviews", "median_positive", "median_price", "free_share",
                 "median_playtime_h", "success_rate", "top_genre"]
    st.dataframe(summary[show_cols].style.format({"median_positive": "{:.1%}", "free_share": "{:.0%}",
                                                  "success_rate": "{:.1%}", "median_price": "${:.2f}",
                                                  "median_playtime_h": "{:.1f} h", "median_reviews": "{:,.0f}"}),
                 hide_index=True, use_container_width=True)
    sample = df[df["segment"].notna()]
    sample = sample.sample(min(5000, len(sample)), random_state=1) if len(sample) else sample
    if not sample.empty:
        fig = px.scatter(sample, x="reviews_total", y="positive_ratio", color="segment", log_x=True, opacity=0.6,
                         hover_name="name", color_discrete_sequence=SEG_COLOURS, title=t["seg_map"])
        fig.update_traces(marker_size=5)
        fig.update_yaxes(tickformat=".0%")
        c1, c2 = st.columns(2)
        show(fig, 440, c1)
        ev = seg["projection_explained_variance"]
        fig = px.scatter(sample, x="pc1", y="pc2", color="segment", opacity=0.6, hover_name="name",
                         color_discrete_sequence=SEG_COLOURS, title=t["seg_pca"].format(a=ev[0], b=ev[1]))
        fig.update_traces(marker_size=5)
        show(fig, 440, c2)


def estimator(t: dict, lang: str, m: dict, df: pd.DataFrame) -> None:
    st.markdown(f"<p class='gs-note'>{t['predict_intro']}</p>", unsafe_allow_html=True)
    st.markdown(f"<div class='gs-callout'>{t['estimator_caveat']}</div>", unsafe_allow_html=True)
    art = artifact()
    with st.form("concept"):
        c1, c2, c3 = st.columns(3)
        price = c1.number_input(t["price"], 0.0, 200.0, 14.99, 1.0)
        genres_sel = c1.multiselect(t["genres"], art["genres"], default=["Indie", "Strategy"])
        cats = c1.multiselect(t["categories"], art["categories"],
                              default=["Single-player", "Steam Achievements", "Steam Cloud"])
        langs = c2.number_input(t["languages"], 1, 120, 8)
        audio = c2.number_input(t["audio_languages"], 0, 120, 1)
        arabic = c2.toggle(t["arabic"], False)
        plats = c2.multiselect(t["platforms"], ["Windows", "macOS", "Linux"], default=["Windows"])
        about = c3.number_input(t["about"], 0, 5000, 350, 50)
        shots = c3.number_input(t["screens"], 0, 60, 10)
        movies = c3.number_input(t["movies"], 0, 20, 2)
        ach = c3.number_input(t["achievements"], 0, 5000, 30)
        prior = c1.number_input(t["prior"], 0, 500, 1)
        selfpub = c2.toggle(t["self_pub"], True)
        month = c3.selectbox(t["month"], list(range(1, 13)), index=9)
        age = c3.selectbox(t["age"], [0, 12, 13, 16, 17, 18])
        go_btn = st.form_submit_button(t["estimate"], type="primary")
    if not go_btn:
        return
    concept = GameConcept(price=price, genres=genres_sel, categories=cats, n_languages=int(langs),
                          n_audio_languages=int(audio), supports_arabic=arabic, windows="Windows" in plats,
                          mac="macOS" in plats, linux="Linux" in plats, about_words=int(about),
                          n_screenshots=int(shots), n_movies=int(movies), achievements=int(ach),
                          dev_prior_releases=int(prior), self_published=selfpub, release_month=int(month),
                          required_age=int(age))
    try:
        prob = float(predict(art, [concept])[0])
    except InvalidGameError as exc:
        st.error(f"{t['invalid']}: {exc}")
        return
    res = m["model"]["results"][m["model"]["selected"]]
    base = res["prevalence"]
    # Percentile against the real 2023 test cohort, from quantiles saved by the pipeline.
    quantiles = np.asarray(m["model"]["test_score_quantiles"])
    pct = float(np.interp(prob, quantiles, np.linspace(0, 1, len(quantiles))))
    c1, c2 = st.columns([1, 2])
    c1.markdown(f"<div class='gs-kpi'><div class='l'>{t['probability']}</div><div class='gs-big'>{prob:.2f}</div>"
                f"<div class='gs-note'>{t['vs_base'].format(b=base)}<br>{t['percentile'].format(p=pct)}</div></div>",
                unsafe_allow_html=True)
    curve = price_curve(art, concept, np.array([0, 2.99, 4.99, 7.99, 9.99, 14.99, 19.99, 24.99, 29.99, 39.99, 59.99]))
    fig = px.line(curve, x="price", y="probability", markers=True, title=t["price_curve"])
    fig.update_traces(line_color=AMBER, line_width=3)
    fig.add_vline(x=price, line_dash="dot", line_color=MUTED)
    fig.update_yaxes(title=None)
    show(fig, 300, c2)


def explorer(t: dict, df: pd.DataFrame) -> None:
    q = st.text_input(t["search"], max_chars=80)
    view = df
    if q:
        ql = q.strip().lower()
        view = df[df["name"].str.lower().str.contains(ql, regex=False, na=False)
                  | df["developer"].str.lower().str.contains(ql, regex=False, na=False)]
    sort = st.radio(t["sort"], ["reviews_total", "rating_lower_bound", "price", "release_date"], horizontal=True)
    view = view.sort_values(sort, ascending=False, na_position="last")
    st.caption(t["results"].format(n=len(view)))
    st.dataframe(
        view[["name", "release_date", "developer", "primary_genre", "price", "reviews_total", "positive_ratio",
              "rating_lower_bound", "peak_ccu", "segment", "successful"]].head(500),
        hide_index=True, use_container_width=True,
        column_config={"positive_ratio": st.column_config.ProgressColumn(format="%.2f", min_value=0, max_value=1),
                       "price": st.column_config.NumberColumn(format="$%.2f"),
                       "release_date": st.column_config.DateColumn(),
                       "successful": st.column_config.CheckboxColumn()})


def method(t: dict, m: dict) -> None:
    res = pd.DataFrame(m["model"]["results"]).T
    st.subheader(t["model_table"])
    cols = ["roc_auc", "pr_auc", "precision_at_100", "precision_at_500", "precision", "recall", "f1", "threshold"]
    st.dataframe(res[cols].astype(float).style.format("{:.3f}"), use_container_width=True)
    q = m["data_quality"]
    st.markdown(f"""
**{t['source']}:** Fronkon Games, *Steam Games Dataset* (Hugging Face `FronkonGames/steam-games-dataset`, MIT),
built from the Steam Store API and SteamSpy. Raw rows {q['rows']:,}; after cleaning {q['rows_after_cleaning']:,}.
Game names and metadata belong to their publishers and Valve.

Split: train {m['model']['split']['train']} ({m['model']['split']['train_rows']:,}),
validation 2022 ({m['model']['split']['validation_rows']:,}), test 2023 ({m['model']['split']['test_rows']:,}).
Selected: **{m['model']['selected']}**. Code: https://github.com/AAhmed339/GameScope-Analytics
""")
    st.image(str(PATHS.figures / "model_importance.png"))


def main() -> None:
    lang = st.sidebar.radio("Language / اللغة", ["ar", "en"], horizontal=True,
                            format_func={"ar": "العربية", "en": "English"}.get)
    t = T[lang]
    css(lang == "ar")
    df_all, m = games(), metrics()
    st.markdown(f"<div class='gs-bar'><div class='gs-logo'>GAME<span>SCOPE</span></div>"
                f"<div class='gs-tag'>{t['tagline'].format(games=len(df_all))}</div></div>",
                unsafe_allow_html=True)
    pages = {"market": t["nav_market"], "genres": t["nav_genres"], "segments": t["nav_segments"],
             "predict": t["nav_predict"], "explore": t["nav_explore"], "method": t["nav_method"]}
    # A horizontal radio styled as a nav bar (see .gs-nav CSS); it is fully supported by AppTest.
    page = st.radio("nav", list(pages), format_func=pages.get, horizontal=True, label_visibility="collapsed",
                    key="nav")
    df = filters(t, df_all)
    {"market": lambda: market(t, df, m), "genres": lambda: genres_pricing(t, df, m),
     "segments": lambda: segments(t, df, m), "predict": lambda: estimator(t, lang, m, df),
     "explore": lambda: explorer(t, df), "method": lambda: method(t, m)}[page]()


main()
