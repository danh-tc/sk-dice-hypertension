"""Knowledge rules K1-K3 with recursive activation (protocol v1.0 §3.1-3.2).

Two independent implementations are kept on purpose:
- `activation()` / `violations()`: vectorised, written from the protocol definitions.
- `RegistryValidator`: driven by configs/rule_registry_v1.csv (activation_expr, domain).
Tests assert they agree on exhaustive state enumerations.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd

from .schema import NA, PAQ_GROUPS

DOMAINS = {"days": (1, 7), "minutes": (10, 1439), "SMD650": (1, 95), "PAD680": (0, 1439)}


def _is_int(x: pd.Series) -> pd.Series:
    return np.isfinite(x) & (np.floor(x) == x)


def activation(df: pd.DataFrame) -> pd.DataFrame:
    """Boolean activation a_c(x) for every child present in df."""
    a = {}
    for p, d, m in PAQ_GROUPS.values():
        if p in df:
            a[d] = a[m] = df[p] == 1
    if "SMQ020" in df:
        a["SMK_STATUS"] = df["SMQ020"] == 1
        a["SMD650"] = (df["SMK_STATUS"] == 2) & a["SMK_STATUS"]
    return pd.DataFrame(a, index=df.index)


def in_domain(child: str, v: pd.Series, k3_domains: dict | None = None) -> pd.Series:
    if k3_domains and child in k3_domains:  # sensitivity K3_obs: per-child observed [min, max]
        lo, hi = k3_domains[child]
        if child == "SMK_STATUS":
            return v.isin([1, 2])
        return _is_int(v) & (v >= lo) & (v <= hi)
    if child == "SMK_STATUS":
        return v.isin([1, 2])
    if child == "SMD650":
        lo, hi = DOMAINS["SMD650"]
    elif child.startswith("PAQ"):
        lo, hi = DOMAINS["days"]
    else:
        lo, hi = DOMAINS["minutes"]
    return _is_int(v) & (v >= lo) & (v <= hi)


def violations(df: pd.DataFrame, k3_domains: dict | None = None) -> pd.DataFrame:
    """Per-child violation flags: columns '<child>|K1', '<child>|K2', '<child>|K3'.
    k3_domains (sensitivity K3_obs) overrides the hard-edit domain per child."""
    a = activation(df)
    out = {}
    for c in a.columns:
        v = df[c]
        out[f"{c}|K1"] = ~a[c] & (v != NA)
        out[f"{c}|K2"] = a[c] & (v == NA)
        out[f"{c}|K3"] = a[c] & (v != NA) & ~in_domain(c, v, k3_domains)
    return pd.DataFrame(out, index=df.index)


def classify(df: pd.DataFrame) -> pd.Series:
    """consistent / OFF-only / ON-only / DOM-only / mixed (protocol §3.2)."""
    v = violations(df)
    off = v.filter(like="|K1").any(axis=1)
    on = v.filter(like="|K2").any(axis=1)
    dom = v.filter(like="|K3").any(axis=1)
    n = off.astype(int) + on.astype(int) + dom.astype(int)
    lab = np.select([n == 0, n > 1, off, on, dom], ["consistent", "mixed", "OFF-only", "ON-only", "DOM-only"], default="?")
    return pd.Series(lab, index=df.index)


def free_domain_ok(df: pd.DataFrame) -> pd.Series:
    ok = pd.Series(True, index=df.index)
    if "PAD680" in df:
        lo, hi = DOMAINS["PAD680"]
        ok &= _is_int(df["PAD680"]) & (df["PAD680"] >= lo) & (df["PAD680"] <= hi)
    for p, _, _ in PAQ_GROUPS.values():
        if p in df:
            ok &= df[p].isin([0, 1])
    if "SMQ020" in df:
        ok &= df["SMQ020"].isin([0, 1])
    return ok


def is_valid(df: pd.DataFrame, k3_domains: dict | None = None) -> pd.Series:
    return ~violations(df, k3_domains).any(axis=1) & free_domain_ok(df)


def observed_domains(train: pd.DataFrame, children: list[str]) -> dict:
    """K3_obs: per-child [min, max] of active (non-⊥) values in the train split."""
    a = activation(train)
    return {c: (float(train.loc[a[c] & (train[c] != NA), c].min()), float(train.loc[a[c] & (train[c] != NA), c].max()))
            for c in children if c in a and c != "SMK_STATUS"}


class RegistryValidator:
    def __init__(self, path: str | Path):
        self.rules = list(csv.DictReader(Path(path).open()))

    @staticmethod
    def _domain(spec: str):
        spec = spec.strip()
        if spec.startswith("int["):
            lo, hi = (int(t) for t in spec[4:-1].split(","))
            return lambda v: float(v).is_integer() and lo <= v <= hi
        vals = {int(t) for t in spec[1:-1].split(",")}
        return lambda v: v in vals

    def row_violations(self, row: dict) -> set[tuple[str, str]]:
        out = set()
        for r in self.rules:
            c = r["child"]
            if c not in row:
                continue
            v = row[c]
            if r["rule_type"] == "domain":
                if not self._domain(r["domain"])(v):
                    out.add(("DOMAIN", c))
                continue
            try:
                act = bool(eval(r["activation_expr"], {}, dict(row)))  # noqa: S307 - trusted repo file
            except NameError:
                continue  # rule refers to a group not in this feature set
            k = r["rule_type"][:2]
            if k == "K1" and not act and v != NA:
                out.add(("K1", c))
            elif k == "K2" and act and v == NA:
                out.add(("K2", c))
            elif k == "K3" and act and v != NA and not self._domain(r["domain"])(v):
                out.add(("K3", c))
        return out
