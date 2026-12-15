"""Semantic-shortcut dependence (protocol v1.0 §3.4). Evaluation-time only; same classifier, no retrain.

For a prediction-valid CF x' (y* = 0, ŷ = 1[p >= 0.5]):
- OFF-dependent: OFF-inc(x') and ŷ(x'; off_mask) != y*
- ON-dependent : ON-inc(x')  and ŷ(x'; on_literal) != y*   (median, nan only; zero -> not identifiable)
- DOM-dependent: DOM-inc(x') and ŷ(clip_D(x'); child) != y*
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .rules import DOMAINS, activation, violations
from .schema import NA

THR = 0.5


def _domain(child: str):
    if child == "SMK_STATUS":
        return None
    if child == "SMD650":
        return DOMAINS["SMD650"]
    return DOMAINS["days"] if child.startswith("PAQ") else DOMAINS["minutes"]


def clip_D(X: pd.DataFrame) -> pd.DataFrame:
    """Project every DOM-inconsistent child (active, != ⊥, not in D_c) to the nearest point of D_c."""
    v = violations(X)
    out = X.copy()
    for col in v.columns:
        c, k = col.split("|")
        if k != "K3":
            continue
        m = v[col].to_numpy()
        if not m.any():
            continue
        x = out.loc[m, c].astype(float)
        if c == "SMK_STATUS":
            out.loc[m, c] = np.where(np.abs(x - 1) <= np.abs(x - 2), 1.0, 2.0)
        else:
            lo, hi = _domain(c)
            out.loc[m, c] = np.clip(np.round(x), lo, hi)
    return out


def inc_flags(X: pd.DataFrame) -> pd.DataFrame:
    v = violations(X)
    return pd.DataFrame({"OFF": v.filter(like="|K1").any(axis=1), "ON": v.filter(like="|K2").any(axis=1),
                         "DOM": v.filter(like="|K3").any(axis=1)}, index=X.index)


def dependence(fitted, X: pd.DataFrame) -> pd.DataFrame:
    """Per prediction-valid CF row: inc flags, re-predicted p and dependence labels (NaN = not applicable)."""
    inc = inc_flags(X)
    res = inc.copy()
    res["p_child"] = fitted.proba(X, "child")
    res["p_off"] = fitted.proba(X, "off_mask")
    identifiable_on = fitted.encoding != "zero"
    res["p_on"] = fitted.proba(X, "on_literal") if identifiable_on else np.nan
    res["p_clip"] = fitted.proba(clip_D(X), "child")
    res["OFF_dep"] = inc["OFF"] & (res["p_off"] >= THR)
    res["ON_dep"] = (inc["ON"] & (res["p_on"] >= THR)) if identifiable_on else np.nan
    res["DOM_dep"] = inc["DOM"] & (res["p_clip"] >= THR)
    return res


def check_P1(fitted, X: pd.DataFrame) -> float:
    """Max |Δp| between child, off_mask, on_literal on valid (factual) rows; P1 requires <= 1e-12."""
    a = fitted.proba(X, "child")
    b = fitted.proba(X, "off_mask")
    c = fitted.proba(X, "on_literal")
    return float(max(np.max(np.abs(a - b)), np.max(np.abs(a - c))))


def on_children_values(X: pd.DataFrame) -> list[float]:
    """Values of children that are switched on while inactive (OFF-inc children), for 'shortcut cost'."""
    a = activation(X)
    vals = []
    for c in a.columns:
        m = (~a[c]) & (X[c] != NA)
        vals += X.loc[m, c].astype(float).tolist()
    return vals


def off_minutes_values(X: pd.DataFrame) -> list[float]:
    a = activation(X)
    vals = []
    for c in a.columns:
        if c.startswith("PAD"):
            m = (~a[c]) & (X[c] != NA)
            vals += X.loc[m, c].astype(float).tolist()
    return vals


def off_values_by_unit(X: pd.DataFrame) -> dict[str, list[float]]:
    """Values of OFF-inconsistent children (switched on while inactive), split by measurement unit."""
    a = activation(X)
    out: dict[str, list[float]] = {"days": [], "minutes": [], "smd650": [], "smk_status": []}
    for c in a.columns:
        m = (~a[c]) & (X[c] != NA)
        unit = ("smk_status" if c == "SMK_STATUS" else "smd650" if c == "SMD650"
                else "days" if c.startswith("PAQ") else "minutes")
        out[unit] += X.loc[m, c].astype(float).tolist()
    return out
