"""kNN plausibility (protocol v1.0 §7.3).

Primary: Gower-type range-normalised L1 in ENCODED space (same family for every encoding):
  d(u,v) = (1/P) Σ_j δ_j, δ_j = |u_j-v_j|/range_j if both observed; `penalty` if exactly one is NaN; 0 if both NaN.
  range_j from encoded train (NaN ignored). d_kNN(x) = mean distance to the k nearest train rows (both classes).
Sensitivity: penalty 0.5; 'euclid' family (nan_euclidean for nan, range-normalised Euclidean for zero/median);
k in {1, 10}; canonical group-aware distance (explanatory only).
"""
from __future__ import annotations

import numpy as np


def encoded_ranges(E_train: np.ndarray) -> np.ndarray:
    lo, hi = np.nanmin(E_train, axis=0), np.nanmax(E_train, axis=0)
    r = hi - lo
    r[~np.isfinite(r) | (r <= 0)] = 1.0
    return r


def gower(Q: np.ndarray, R: np.ndarray, rng: np.ndarray, penalty: float = 1.0) -> np.ndarray:
    """(nQ x nR) distances; chunk Q upstream if large."""
    Qn, Rn = Q / rng, R / rng
    qn, rn = np.isnan(Qn), np.isnan(Rn)
    D = np.zeros((Q.shape[0], R.shape[0]))
    for j in range(Q.shape[1]):
        a, b = Qn[:, j][:, None], Rn[:, j][None, :]
        one = qn[:, j][:, None] ^ rn[:, j][None, :]
        both = qn[:, j][:, None] & rn[:, j][None, :]
        dj = np.abs(a - b)
        dj = np.where(one, penalty, np.where(both, 0.0, dj))
        D += dj
    return D / Q.shape[1]


def euclid(Q: np.ndarray, R: np.ndarray, rng: np.ndarray) -> np.ndarray:
    Qn, Rn = Q / rng, R / rng
    if np.isnan(Qn).any() or np.isnan(Rn).any():
        from sklearn.metrics.pairwise import nan_euclidean_distances
        return nan_euclidean_distances(Qn, Rn)
    from sklearn.metrics.pairwise import euclidean_distances
    return euclidean_distances(Qn, Rn)


def knn_mean(D: np.ndarray, k: int) -> np.ndarray:
    k = min(k, D.shape[1])
    part = np.partition(D, k - 1, axis=1)[:, :k]
    return part.mean(axis=1)


def d_knn(Q: np.ndarray, R: np.ndarray, rng: np.ndarray, ks=(5, 1, 10), family: str = "gower",
          penalty: float = 1.0, chunk: int = 512) -> dict[int, np.ndarray]:
    out = {k: np.empty(Q.shape[0]) for k in ks}
    for s in range(0, Q.shape[0], chunk):
        q = Q[s:s + chunk]
        D = gower(q, R, rng, penalty) if family == "gower" else euclid(q, R, rng)
        for k in ks:
            out[k][s:s + chunk] = knn_mean(D, k)
    return out


def group_aware_canonical(Q: np.ndarray, R: np.ndarray, space) -> np.ndarray:
    """Canonical group-aware distance: activation change of a group costs 1; within active |Δ|/range;
    free features |Δ|/range; SMOKING: SMK_STATUS change costs 1, else SMD650 |Δ|/range. Explanatory only."""
    from .schema import PAQ_GROUPS
    ix, rg = space.idx, space.range
    D = np.zeros((Q.shape[0], R.shape[0]))
    for f in ("BMXBMI", "PAD680"):
        j = ix[f]
        D += np.abs(Q[:, j][:, None] - R[:, j][None, :]) / rg[j]
    for p, d, m in PAQ_GROUPS.values():
        jp, jd, jm = ix[p], ix[d], ix[m]
        diff_state = Q[:, jp][:, None] != R[:, jp][None, :]
        within = (np.abs(Q[:, jd][:, None] - R[:, jd][None, :]) / rg[jd]
                  + np.abs(Q[:, jm][:, None] - R[:, jm][None, :]) / rg[jm])
        D += np.where(diff_state, 1.0, within)
    if "SMK_STATUS" in ix:
        js, jc = ix["SMK_STATUS"], ix["SMD650"]
        diff_state = Q[:, js][:, None] != R[:, js][None, :]
        within = np.abs(Q[:, jc][:, None] - R[:, jc][None, :]) / rg[jc]
        D += np.where(diff_state, 1.0, within)
    return D
