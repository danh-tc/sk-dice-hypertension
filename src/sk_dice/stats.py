"""Participant-cluster bootstrap (protocol v1.0 §8): resample SEQN, keep all (seed, query) rows of a participant."""
from __future__ import annotations

import numpy as np
import pandas as pd

B_DEFAULT = 2000
RNG_SEED = 2027  # fixed, documented


def cluster_weights(clusters: np.ndarray, B: int = B_DEFAULT, seed: int = RNG_SEED):
    """Unique cluster ids and a (B x C) matrix of resample counts (multinomial = sampling C clusters w/ replacement)."""
    u, inv = np.unique(clusters, return_inverse=True)
    rng = np.random.default_rng(seed)
    W = rng.multinomial(len(u), np.full(len(u), 1.0 / len(u)), size=B).astype(float)
    return u, inv, W


def _sum_by(inv, x, C):
    return np.bincount(inv, weights=np.asarray(x, float), minlength=C)


def ratio_ci(df: pd.DataFrame, num: str, den: str, cluster: str = "SEQN", levels=(0.95,), B: int = B_DEFAULT,
             seed: int = RNG_SEED) -> dict:
    """Ratio sum(num)/sum(den) with percentile CIs from the cluster bootstrap."""
    u, inv, W = cluster_weights(df[cluster].to_numpy(), B, seed)
    n, d = _sum_by(inv, df[num].fillna(0), len(u)), _sum_by(inv, df[den].fillna(0), len(u))
    est = n.sum() / d.sum() if d.sum() > 0 else np.nan
    with np.errstate(invalid="ignore", divide="ignore"):
        bs = (W @ n) / (W @ d)
    out = {"est": est, "num": float(n.sum()), "den": float(d.sum()), "n_clusters": len(u)}
    for lv in levels:
        a = (1 - lv) / 2
        lo, hi = np.nanquantile(bs, [a, 1 - a]) if np.isfinite(bs).any() else (np.nan, np.nan)
        out[f"lo_{lv:.4f}"], out[f"hi_{lv:.4f}"] = float(lo), float(hi)
    return out


def ratio_diff_ci(df: pd.DataFrame, numA: str, denA: str, numB: str, denB: str, cluster: str = "SEQN",
                  levels=(0.95,), B: int = B_DEFAULT, seed: int = RNG_SEED) -> dict:
    """Paired difference of two ratios (A - B) computed on the same resampled participants."""
    u, inv, W = cluster_weights(df[cluster].to_numpy(), B, seed)
    s = {k: _sum_by(inv, df[k].fillna(0), len(u)) for k in (numA, denA, numB, denB)}
    est = s[numA].sum() / s[denA].sum() - s[numB].sum() / s[denB].sum()
    with np.errstate(invalid="ignore", divide="ignore"):
        bs = (W @ s[numA]) / (W @ s[denA]) - (W @ s[numB]) / (W @ s[denB])
    out = {"est": est, "n_clusters": len(u)}
    for lv in levels:
        a = (1 - lv) / 2
        lo, hi = np.nanquantile(bs, [a, 1 - a])
        out[f"lo_{lv:.4f}"], out[f"hi_{lv:.4f}"] = float(lo), float(hi)
    return out


def auroc(score: np.ndarray, label: np.ndarray) -> float:
    """Rank-based AUROC (ties averaged)."""
    label = np.asarray(label, bool)
    n1, n0 = label.sum(), (~label).sum()
    if n1 == 0 or n0 == 0:
        return np.nan
    r = pd.Series(score).rank(method="average").to_numpy()
    return float((r[label].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def auroc_ci(score, label, clusters, levels=(0.95,), B: int = B_DEFAULT, seed: int = RNG_SEED) -> dict:
    score, label = np.asarray(score, float), np.asarray(label, bool)
    u, inv = np.unique(clusters, return_inverse=True)
    rng = np.random.default_rng(seed)
    members = [np.flatnonzero(inv == i) for i in range(len(u))]
    bs = np.empty(B)
    for b in range(B):
        pick = rng.integers(0, len(u), len(u))
        idx = np.concatenate([members[i] for i in pick])
        bs[b] = auroc(score[idx], label[idx])
    out = {"est": auroc(score, label), "n_pos": int(label.sum()), "n_neg": int((~label).sum()), "n_clusters": len(u)}
    for lv in levels:
        a = (1 - lv) / 2
        lo, hi = np.nanquantile(bs, [a, 1 - a]) if np.isfinite(bs).any() else (np.nan, np.nan)
        out[f"lo_{lv:.4f}"], out[f"hi_{lv:.4f}"] = float(lo), float(hi)
    return out


def bonferroni_level(cells: int = 6, alpha: float = 0.05) -> float:
    return 1 - alpha / cells
