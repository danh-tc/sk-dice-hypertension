"""Independent G1 audit (does NOT import sk_dice). Reader: pyreadstat (not pandas.read_sas).

python audit/g1_independent_audit.py --raw data/raw --out reports/g1_audit
Rules are re-coded here directly from the CDC codebooks (PAQ_J/PAQ_I, SMQ_J/SMQ_I), not from the registry.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat

CYC = {"J": ("2017-2018", "_J"), "I": ("2015-2016", "_I")}
GROUPS = [("VIG_WORK", "PAQ605", "PAQ610", "PAD615"), ("MOD_WORK", "PAQ620", "PAQ625", "PAD630"),
          ("TRANSPORT", "PAQ635", "PAQ640", "PAD645"), ("VIG_REC", "PAQ650", "PAQ655", "PAD660"),
          ("MOD_REC", "PAQ665", "PAQ670", "PAD675")]


def read(raw, cyc, name):
    folder, suf = CYC[cyc]
    df, _ = pyreadstat.read_xport(str(Path(raw) / folder / f"{name}{suf}.xpt"))
    return df


def ibm_to_float(b: bytes) -> float:
    """Reference IBM System/360 double decode (SAS XPORT v5)."""
    if b == b"\x00" * 8:
        return 0.0
    sign = -1.0 if b[0] & 0x80 else 1.0
    exp = (b[0] & 0x7F) - 64
    mant = int.from_bytes(b[1:], "big") / float(1 << 56)
    return sign * mant * 16.0 ** exp


def xpt_zero_check(raw):
    out = {}
    # 1) how true zero is encoded and decoded by a reference decoder vs pandas' decoder
    zero = b"\x00" * 8
    out["reference_decode_of_8_zero_bytes"] = ibm_to_float(zero)
    try:
        from pandas.io.sas.sas_xport import _parse_float_vec
        out["pandas_decode_of_8_zero_bytes"] = float(_parse_float_vec(np.frombuffer(zero, dtype="S8"))[0])
    except Exception as e:  # pragma: no cover
        out["pandas_decode_of_8_zero_bytes"] = f"unavailable: {e}"
    # 2) compare readers cell by cell on the columns the protocol uses
    cols = {"BPX": [f"BPXDI{i}" for i in range(1, 5)], "SMQ": ["SMD641"], "PAQ": ["PAD680"]}
    for cyc, (folder, suf) in CYC.items():
        for name, cs in cols.items():
            p = Path(raw) / folder / f"{name}{suf}.xpt"
            a = pd.read_sas(p, format="xport")
            b, _ = pyreadstat.read_xport(str(p))
            for c in cs:
                tiny = int(((a[c].abs() > 0) & (a[c].abs() < 1e-70)).sum())
                zeros_pyreadstat = int((b[c] == 0).sum())
                both_nan = (a[c].isna() & b[c].isna())
                diff = ((a[c] - b[c]).abs() > 1e-9) & ~both_nan
                out[f"{cyc}.{name}.{c}"] = {"pandas_tiny_nonzero": tiny, "pyreadstat_exact_zero": zeros_pyreadstat,
                                             "cells_differing_gt_1e-9": int(diff.sum())}
    return out


def cohort(raw, cyc, smoking=True, dbp0_missing=True, return_log=False):
    demo = read(raw, cyc, "DEMO")[["SEQN", "RIDAGEYR", "RIAGENDR"]]
    bpx = read(raw, cyc, "BPX")
    bmx = read(raw, cyc, "BMX")[["SEQN", "BMXBMI"]]
    paq = read(raw, cyc, "PAQ")
    m = demo.merge(bpx, on="SEQN").merge(bmx, on="SEQN").merge(paq, on="SEQN")
    if smoking:
        m = m.merge(read(raw, cyc, "SMQ")[["SEQN", "SMQ020", "SMQ040", "SMD641", "SMD650"]], on="SEQN")
    log = []
    keep = m["RIDAGEYR"] >= 18
    log.append(("age", int((~keep).sum())))
    m = m[keep]
    sy = m[[f"BPXSY{i}" for i in range(1, 5)]]
    di = m[[f"BPXDI{i}" for i in range(1, 5)]]
    if dbp0_missing:
        di = di.mask(di == 0)
    s, d = sy.mean(axis=1), di.mean(axis=1)
    ok = s.notna() & d.notna() & m["BMXBMI"].notna() & m["PAD680"].between(0, 1439)
    log.append(("bp/bmi/pad680", int((~ok).sum())))
    m, s, d = m[ok], s[ok], d[ok]
    y = ((s >= 140) | (d >= 90)).astype(int)
    ok = pd.Series(True, index=m.index)
    for g, p, dd, mm in GROUPS:
        yes, no = m[p] == 1, m[p] == 2
        good_on = yes & m[dd].between(1, 7) & m[mm].between(10, 1439)
        good_off = no & m[dd].isna() & m[mm].isna()
        ok &= good_on | good_off
    log.append(("paq", int((~ok).sum())))
    m, y = m[ok], y[ok]
    if smoking:
        never = (m["SMQ020"] == 2) & m["SMQ040"].isna() & m["SMD650"].isna()
        former = (m["SMQ020"] == 1) & (m["SMQ040"] == 3) & m["SMD650"].isna()
        current = (m["SMQ020"] == 1) & m["SMQ040"].isin([1, 2]) & m["SMD650"].between(1, 95)
        ok = never | former | current
        log.append(("smq", int((~ok).sum())))
        m, y = m[ok], y[ok]
        m = m.assign(SMK=np.select([m["SMQ020"] == 2, m["SMQ040"] == 3], [0, 1], 2))
    m = m.assign(y=y)
    return (m, log) if return_log else m


def semantic_check(m, smoking):
    """Independent codebook rules on the canonical view (parent 1/0, child value or 0=N/A)."""
    bad = pd.Series(False, index=m.index)
    for g, p, dd, mm in GROUPS:
        on = m[p] == 1
        dv = m[dd].fillna(0).where(on, m[dd].fillna(0))
        mv = m[mm].fillna(0)
        bad |= ~on & ((dv != 0) | (mv != 0))
        bad |= on & ~(dv.between(1, 7) & (dv % 1 == 0) & mv.between(10, 1439) & (mv % 1 == 0))
    if smoking:
        cig = m["SMD650"].fillna(0)
        bad |= (m["SMK"] == 0) & ((m["SMQ020"] != 2) | (cig != 0))
        bad |= (m["SMK"] == 1) & (cig != 0)
        bad |= (m["SMK"] == 2) & ~cig.between(1, 95)
    bad |= ~m["PAD680"].between(0, 1439)
    return int((~bad).sum()), int(len(m))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="reports/g1_audit")
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    res = {"reader": f"pyreadstat {pyreadstat.__version__}", "xpt_zero": xpt_zero_check(a.raw)}
    for cyc in CYC:
        full, log = cohort(a.raw, cyc, smoking=True, return_log=True)
        po = cohort(a.raw, cyc, smoking=False)
        legacy = cohort(a.raw, cyc, smoking=False, dbp0_missing=False)
        r = {
            "full_n_pos": [len(full), int(full["y"].sum())],
            "paq_only_n_pos": [len(po), int(po["y"].sum())],
            "legacy_rule_n_pos": [len(legacy), int(legacy["y"].sum())],
            "full_exclusions_by_block": log,
            "smk_never_former_current": [int((full["SMK"] == k).sum()) for k in (0, 1, 2)],
            "structural_na_share_full": {g: round(float((full[p] == 2).mean()), 4) for g, p, _, _ in GROUPS},
            "smd650_na_share": round(float((full["SMK"] != 2).mean()), 4),
            "semantic_valid_full": semantic_check(full, True),
            "semantic_valid_paq_only": semantic_check(po, False),
        }
        res[cyc] = r
    Path(a.out, "audit_summary.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    sys.exit(main())
