"""Cohort construction from raw NHANES XPT (protocol v1.0 §4, 02 §6).

All exclusions are logged in order. Canonical output: parents 1/0, children value or 0 (= structural N/A),
SMK_STATUS 0/1/2, label y.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .schema import NA, PAQ_GROUPS

CYCLES = {"J": ("2017-2018", "_J"), "I": ("2015-2016", "_I")}
FILES = ["DEMO", "BPX", "BMX", "PAQ", "SMQ"]
SBP = [f"BPXSY{i}" for i in range(1, 5)]
DBP = [f"BPXDI{i}" for i in range(1, 5)]
MIN_HARD = (10, 1439)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


XPORT_ZERO_EPS = 1e-70


def fix_xport_zeros(df: pd.DataFrame) -> pd.DataFrame:
    """pandas.read_sas decodes SAS XPORT 0 as ~5.4e-79 (IBM float artefact). Map |x| < 1e-70 to exact 0."""
    num = df.select_dtypes(include="number").columns
    vals = df[num]
    df[num] = vals.mask(vals.abs() < XPORT_ZERO_EPS, 0.0)
    return df


def load_raw(raw_dir: Path, cycle: str) -> dict[str, pd.DataFrame]:
    folder, suf = CYCLES[cycle]
    out = {}
    for name in FILES:
        cands = [raw_dir / folder / f"{name}{suf}.{ext}" for ext in ("xpt", "XPT")]
        path = next((p for p in cands if p.exists()), None)
        if path is None:
            raise FileNotFoundError(f"missing {name}{suf}.xpt in {raw_dir / folder}")
        df = pd.read_sas(path, format="xport")
        df = fix_xport_zeros(df)
        df["SEQN"] = df["SEQN"].astype(int)
        out[name] = df
    return out


@dataclass
class Cohort:
    data: pd.DataFrame                      # canonical + label + SEQN (+ RIDEXPRG)
    log: list[dict] = field(default_factory=list)
    extras: dict = field(default_factory=dict)


def _step(log, df, keep, reason):
    n_drop = int((~keep).sum())
    log.append({"step": reason, "excluded": n_drop, "remaining": int(keep.sum())})
    return df[keep].copy()


def build_cohort(raw: dict[str, pd.DataFrame], use_smoking: bool = True, min_age: int = 18,
                 dbp_zero_as_missing: bool = True, exclude_pregnant: bool = False) -> Cohort:
    log: list[dict] = []
    extras: dict = {}
    demo = raw["DEMO"][["SEQN", "RIDAGEYR", "RIAGENDR"] + (["RIDEXPRG"] if "RIDEXPRG" in raw["DEMO"] else [])]
    bpx = raw["BPX"][["SEQN"] + [c for c in SBP + DBP if c in raw["BPX"]]]
    bmx = raw["BMX"][["SEQN", "BMXBMI"]]
    paq = raw["PAQ"][["SEQN"] + [v for g in PAQ_GROUPS.values() for v in g] + ["PAD680"]]
    df = demo.merge(bpx, on="SEQN").merge(bmx, on="SEQN").merge(paq, on="SEQN")
    if use_smoking:
        smq = raw["SMQ"][["SEQN", "SMQ020", "SMQ040", "SMD641", "SMD650"]]
        df = df.merge(smq, on="SEQN")
    log.append({"step": "inner_join", "excluded": 0, "remaining": len(df)})

    df = _step(log, df, df["RIDAGEYR"] >= min_age, f"age_lt_{min_age}")

    sbp = df[[c for c in SBP if c in df]]
    dbp = df[[c for c in DBP if c in df]]
    extras["dbp_zero_readings"] = int((dbp == 0).sum().sum())
    extras["dbp_zero_persons"] = int((dbp == 0).any(axis=1).sum())
    if dbp_zero_as_missing:
        dbp = dbp.where(dbp > 0)
    df["SBP_MEAN"] = sbp.mean(axis=1, skipna=True)
    df["DBP_MEAN"] = dbp.mean(axis=1, skipna=True)
    df = _step(log, df, df["SBP_MEAN"].notna(), "no_valid_sbp")
    df = _step(log, df, df["DBP_MEAN"].notna(), "no_valid_dbp")
    df["y"] = ((df["SBP_MEAN"] >= 140) | (df["DBP_MEAN"] >= 90)).astype(int)

    df = _step(log, df, df["BMXBMI"].notna(), "bmi_missing")
    pad = df["PAD680"]
    df = _step(log, df, pad.notna(), "pad680_missing")
    df = _step(log, df, ~df["PAD680"].isin([7777, 9999]), "pad680_refused_or_dk")
    df = _step(log, df, df["PAD680"].between(0, 1439), "pad680_out_of_range")

    for g, (p, d, m) in PAQ_GROUPS.items():
        df = _step(log, df, df[p].isin([1, 2]), f"{g}.parent_unknown(7/9/missing)")
        on = df[p] == 1
        bad_d = on & ~df[d].between(1, 7)
        bad_m = on & ~df[m].between(*MIN_HARD)
        df = _step(log, df, ~(on & df[d].isin([77, 99])), f"{g}.days_refused_or_dk")
        on = df[p] == 1
        df = _step(log, df, ~(on & df[m].isin([7777, 9999])), f"{g}.minutes_refused_or_dk")
        on = df[p] == 1
        df = _step(log, df, ~(on & df[d].isna()), f"{g}.days_missing")
        on = df[p] == 1
        df = _step(log, df, ~(on & df[m].isna()), f"{g}.minutes_missing")
        on = df[p] == 1
        bad = on & (~df[d].between(1, 7) | ~df[m].between(*MIN_HARD))
        df = _step(log, df, ~bad, f"{g}.child_out_of_hard_edit")
        off = df[p] == 2
        df = _step(log, df, ~(off & (df[d].notna() | df[m].notna())), f"{g}.off_but_child_present")
        del bad_d, bad_m

    if use_smoking:
        df = _step(log, df, df["SMQ020"].isin([1, 2]), "SMQ020_unknown(7/9/missing)")
        ever = df["SMQ020"] == 1
        df = _step(log, df, ~(ever & ~df["SMQ040"].isin([1, 2, 3])), "SMQ040_unknown_for_ever_smoker")
        never = df["SMQ020"] == 2
        df = _step(log, df, ~(never & (df["SMQ040"].notna() | df["SMD650"].notna())), "never_smoker_but_child_present")
        cur = df["SMQ040"].isin([1, 2])
        s2 = cur & df["SMD650"].isna() & (df["SMD641"] == 0)
        extras["s2_smd641_zero_current_missing_smd650"] = int(s2.sum())
        extras["s2_base_n"] = len(df)
        df = _step(log, df, ~s2, "S2_current_smoker_smd641_zero_no_smd650")
        cur = df["SMQ040"].isin([1, 2])
        df = _step(log, df, ~(cur & df["SMD650"].isin([777, 999])), "SMD650_refused_or_dk")
        cur = df["SMQ040"].isin([1, 2])
        df = _step(log, df, ~(cur & df["SMD650"].isna()), "SMD650_missing_for_current_smoker")
        cur = df["SMQ040"].isin([1, 2])
        df = _step(log, df, ~(cur & ~df["SMD650"].between(1, 95)), "SMD650_out_of_hard_edit")
        former = df["SMQ040"] == 3
        df = _step(log, df, ~(former & df["SMD650"].notna()), "former_smoker_but_SMD650_present")

    if exclude_pregnant and "RIDEXPRG" in df:
        df = _step(log, df, df["RIDEXPRG"] != 1, "pregnant")

    # ---- canonical representation ----
    can = pd.DataFrame({"SEQN": df["SEQN"].values}, index=df.index)
    can["RIDAGEYR"] = df["RIDAGEYR"]
    can["RIAGENDR"] = df["RIAGENDR"]
    can["BMXBMI"] = df["BMXBMI"]
    can["PAD680"] = df["PAD680"]
    for p, d, m in PAQ_GROUPS.values():
        on = df[p] == 1
        can[p] = on.astype(int)
        can[d] = np.where(on, df[d], NA)
        can[m] = np.where(on, df[m], NA)
    if use_smoking:
        can["SMQ020"] = (df["SMQ020"] == 1).astype(int)
        can["SMK_STATUS"] = np.select([df["SMQ020"] == 2, df["SMQ040"] == 3, df["SMQ040"].isin([1, 2])],
                                      [0, 1, 2], default=-1)
        can["SMD650"] = np.where(can["SMK_STATUS"] == 2, df["SMD650"], NA)
    can["y"] = df["y"]
    can["SBP_MEAN"] = df["SBP_MEAN"]
    can["DBP_MEAN"] = df["DBP_MEAN"]
    if "RIDEXPRG" in df:
        can["RIDEXPRG"] = df["RIDEXPRG"]
    return Cohort(can.reset_index(drop=True), log, extras)
