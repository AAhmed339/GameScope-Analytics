"""Statistical tests for the market report."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def kruskal_by_group(df: pd.DataFrame, value: str, group: str) -> dict:
    samples = [g[value].dropna().to_numpy() for _, g in df.groupby(group, observed=True) if g[value].notna().sum() > 20]
    h, p = stats.kruskal(*samples)
    n = sum(len(s) for s in samples)
    eps2 = (h - len(samples) + 1) / (n - len(samples))  # epsilon-squared effect size
    return {"test": "Kruskal-Wallis", "value": value, "group": group, "h": float(h), "p_value": float(p),
            "epsilon_squared": float(eps2), "groups": len(samples)}


def mann_whitney(a: pd.Series, b: pd.Series, label: str) -> dict:
    a, b = a.dropna(), b.dropna()
    u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    return {"test": "Mann-Whitney U", "comparison": label, "u": float(u), "p_value": float(p),
            "rank_biserial": float(2 * u / (len(a) * len(b)) - 1),
            "median_a": float(a.median()), "median_b": float(b.median()), "n_a": len(a), "n_b": len(b)}


def chi_square(df: pd.DataFrame, a: str, b: str) -> dict:
    table = pd.crosstab(df[a], df[b])
    chi2, p, dof, _ = stats.chi2_contingency(table)
    v = np.sqrt(chi2 / (table.to_numpy().sum() * (min(table.shape) - 1)))
    return {"test": "Chi-square", "variables": f"{a} x {b}", "chi2": float(chi2), "dof": int(dof),
            "p_value": float(p), "cramers_v": float(v)}


def spearman(df: pd.DataFrame, x: str, y: str) -> dict:
    sub = df[[x, y]].dropna()
    rho, p = stats.spearmanr(sub[x], sub[y])
    return {"test": "Spearman", "x": x, "y": y, "rho": float(rho), "p_value": float(p), "n": int(len(sub))}


def wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = successes / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (float(centre - half), float(centre + half))
