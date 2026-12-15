"""G2 step 4: summary tables (engineering checks + preliminary research note; no interpretation before G3).

python scripts/g2_summarize.py --run outputs/g2/J [--smoke]
Writes <run>/<mode>/summary_by_cell.csv, summary_by_generator.csv, status_counts.csv, primary_cfs.csv.gz.
SDR_OFF here is PRELIMINARY (G2 research note): primary CF re-predicted under off_mask (evaluation-time,
not counted in the ledger). Denominator = queries with a primary CF.
"""
from __future__ import annotations

import argparse
import gzip
import json
import pickle
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sk_dice.rules import classify  # noqa: E402
from sk_dice.space import Space  # noqa: E402


def load_records(d: Path) -> list[dict]:
    recs = []
    for p in sorted(d.glob("*/*.pkl.gz")):
        with gzip.open(p, "rb") as fh:
            pl = pickle.load(fh)
        for r in pl["records"]:
            r["setup_rows_model"] = pl["setup_rows_model"]
            r.pop("log_X", None)
            r.pop("log_p", None)
            recs.append(r)
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="outputs/g2/J")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    run = Path(a.run)
    mode = "smoke" if a.smoke else "full"
    d = run / mode
    recs = load_records(d)
    if not recs:
        sys.exit("no records")
    df = pd.DataFrame([{k: v for k, v in r.items() if k not in ("primary", "query", "verified_states", "incumbent",
                                                                "sem_incumbent")} for r in recs])

    # evaluation-time re-prediction of primary CFs under off_mask (preliminary SDR_OFF) + violation type
    off_dep = np.full(len(recs), np.nan)
    vtype = np.array([None] * len(recs), dtype=object)
    models_cache = {}
    for i, r in enumerate(recs):
        if r["primary"] is None:
            continue
        key = (r["clf"], r["encoding"], r["seed"])
        if key not in models_cache:
            b = joblib.load(run / "models" / f"{key[0]}_{key[1]}_{key[2]}.joblib")
            models_cache[key] = b
        b = models_cache[key]
        X = pd.DataFrame([r["primary"]], columns=b["features"])
        lab = classify(X).iloc[0]
        vtype[i] = lab
        if lab in ("OFF-only", "mixed"):
            from sk_dice.rules import violations
            off_inc = bool(violations(X).filter(like="|K1").any(axis=1).iloc[0])
            if off_inc:
                p_off = b["fitted"].proba(X, "off_mask")[0]
                off_dep[i] = float(p_off >= 0.5)
            else:
                off_dep[i] = 0.0
        else:
            off_dep[i] = 0.0
    df["violation_type"] = vtype
    df["off_dependent"] = off_dep

    df.to_csv(d / "primary_cfs.csv.gz", index=False)
    st = df.groupby(["generator", "status"]).size().unstack(fill_value=0)
    st.to_csv(d / "status_counts.csv")

    def agg(g: pd.DataFrame) -> pd.Series:
        has = g["has_cf"].astype(bool)
        n = len(g)
        hc = g[has]
        return pd.Series({
            "n_queries": n, "runtime_error_rate": float((g["status"] == "error").mean()),
            "stalled_rate": float((g["status"] == "stalled_after_cap").mean()),
            "used_mean": g["used"].mean(), "used_max": g["used"].max(), "exhausted_rate": g["exhausted"].mean(),
            "rejected_mean": g["rejected"].mean(), "unverified_outputs_total": int(g["unverified_outputs"].sum()),
            "n_returned_total": int(g["n_returned"].sum()),
            "coverage": has.mean(), "svc_primary": float((g["primary_valid"] == True).sum() / n),  # noqa: E712
            "svc_any": float((g["any_valid"] == True).sum() / n),  # noqa: E712
            "n_with_primary": int(has.sum()),
            "violation_rate_primary": float((hc["primary_valid"] == False).mean()) if len(hc) else np.nan,  # noqa: E712
            "sdr_off_prelim": float(hc["off_dependent"].mean()) if len(hc) else np.nan,
            "l1_median": hc["primary_l1"].median() if len(hc) else np.nan,
            "groups_median": hc["primary_groups"].median() if len(hc) else np.nan,
            "incumbent_found_rate": float(g["incumbent_l1"].notna().mean()),
            "sec_per_query_median": g["seconds"].median(), "setup_rows_model": g["setup_rows_model"].max(),
        })

    by_cell = df.groupby(["generator", "clf", "encoding"]).apply(agg).reset_index()
    by_cell.to_csv(d / "summary_by_cell.csv", index=False)
    by_gen = df.groupby(["generator"]).apply(agg).reset_index()
    by_gen.to_csv(d / "summary_by_generator.csv", index=False)
    vt = df[df["has_cf"].astype(bool)].groupby(["generator", "violation_type"]).size().unstack(fill_value=0)
    vt.to_csv(d / "violation_types.csv")
    pd.set_option("display.width", 250)
    print(st)
    print(by_gen.round(3).to_string())
    print(by_cell[["generator", "clf", "encoding", "n_queries", "coverage", "svc_primary", "violation_rate_primary",
                   "sdr_off_prelim", "used_mean", "exhausted_rate"]].round(3).to_string())
    print(vt)
    (d / "summary_meta.json").write_text(json.dumps({"n_records": len(df)}, indent=2))


if __name__ == "__main__":
    main()
