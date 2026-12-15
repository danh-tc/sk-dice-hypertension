"""G1: data preparation + knowledge audit (protocol v1.0, 03 §G1).

python scripts/g1_prepare.py --raw data/raw --out reports/g1
Writes CSV/JSON tables to --out and processed canonical cohorts to data/processed/.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sk_dice import data as D  # noqa: E402
from sk_dice.rules import RegistryValidator, activation, classify, free_domain_ok, is_valid, violations  # noqa: E402
from sk_dice.schema import NA, PAQ_GROUPS, canonical_features, children  # noqa: E402

REQUIRED_VARS = {
    "DEMO": ["SEQN", "RIDAGEYR", "RIAGENDR", "RIDEXPRG"],
    "BPX": ["SEQN"] + D.SBP + D.DBP,
    "BMX": ["SEQN", "BMXBMI"],
    "PAQ": ["SEQN"] + [v for g in PAQ_GROUPS.values() for v in g] + ["PAD680"],
    "SMQ": ["SEQN", "SMQ020", "SMQ040", "SMD641", "SMD650"],
}


def value_counts(s: pd.Series, top=30) -> dict:
    vc = s.value_counts(dropna=False).sort_index()
    return {("NaN" if (isinstance(k, float) and np.isnan(k)) else str(k)): int(v) for k, v in vc.head(top).items()}


def smq_audit(raw: dict, base_seqn: set) -> dict:
    """S1/S4: cross-tab on adults who are in the PAQ-only cohort (before SMQ exclusions)."""
    s = raw["SMQ"][raw["SMQ"]["SEQN"].isin(base_seqn)].copy()
    s["SMD650_state"] = np.select([s["SMD650"].isna(), s["SMD650"].between(1, 95), s["SMD650"].isin([777, 999])],
                                  ["missing", "1-95", "refused/dk"], default="other")
    s["SMD641_state"] = np.select([s["SMD641"].isna(), s["SMD641"] == 0, s["SMD641"].between(1, 30)],
                                  ["missing", "0", "1-30"], default="other")
    xt = s.groupby(["SMQ020", "SMQ040", "SMD650_state", "SMD641_state"], dropna=False).size().reset_index(name="n")
    expected = (
        ((s["SMQ020"] == 2) & s["SMQ040"].isna() & s["SMD650"].isna())
        | ((s["SMQ020"] == 1) & (s["SMQ040"] == 3) & s["SMD650"].isna())
        | ((s["SMQ020"] == 1) & s["SMQ040"].isin([1, 2]) & s["SMD650"].notna())
    )
    unknown = s["SMQ020"].isin([7, 9]) | s["SMQ020"].isna() | ((s["SMQ020"] == 1) & ~s["SMQ040"].isin([1, 2, 3]))
    s2 = (s["SMQ040"].isin([1, 2])) & s["SMD650"].isna() & (s["SMD641"] == 0)
    unexplained = ~expected & ~unknown & ~s2
    return {
        "n": int(len(s)),
        "crosstab": xt,
        "expected_skip_pattern": int(expected.sum()),
        "unknown_codes": int(unknown.sum()),
        "s2_rows": int(s2.sum()),
        "unexplained_inconsistent": int(unexplained.sum()),
        "unexplained_share": float(unexplained.mean()) if len(s) else float("nan"),
        "values": {"SMQ020": value_counts(s["SMQ020"]), "SMQ040": value_counts(s["SMQ040"]),
                   "SMD650_outside_1_95": value_counts(s.loc[~s["SMD650"].between(1, 95), "SMD650"])},
    }


def cohort_stats(c: D.Cohort, use_smoking: bool) -> dict:
    df = c.data
    st = {
        "n": int(len(df)), "positives": int(df["y"].sum()), "prevalence": float(df["y"].mean()),
        "age_mean": float(df["RIDAGEYR"].mean()), "age_sd": float(df["RIDAGEYR"].std()),
        "female_share": float((df["RIAGENDR"] == 2).mean()),
        "pregnant_n": int((df.get("RIDEXPRG", pd.Series(dtype=float)) == 1).sum()),
        "bmi_mean": float(df["BMXBMI"].mean()),
        "dbp_zero_readings_before_exclusion": c.extras.get("dbp_zero_readings"),
        "dbp_zero_persons_before_exclusion": c.extras.get("dbp_zero_persons"),
        "structural_na": {g: int((df[p] == 0).sum()) for g, (p, _, _) in PAQ_GROUPS.items()},
        "structural_na_share": {g: float((df[p] == 0).mean()) for g, (p, _, _) in PAQ_GROUPS.items()},
        "observed_child_ranges": {ch: [float(df.loc[df[ch] != NA, ch].min()), float(df.loc[df[ch] != NA, ch].max())]
                                  for ch in children(use_smoking) if (df[ch] != NA).any()},
    }
    if use_smoking:
        st["smk_status_counts"] = {int(k): int(v) for k, v in df["SMK_STATUS"].value_counts().sort_index().items()}
        st["smd650_structural_na_share"] = float((df["SMD650"] == NA).mean())
        st["smk_status_structural_na_share"] = float((df["SMK_STATUS"] == NA).mean())
        st["s2_rows_excluded"] = c.extras.get("s2_smd641_zero_current_missing_smd650")
    return st


def rule_check(df: pd.DataFrame, use_smoking: bool, registry: Path) -> dict:
    feats = canonical_features(use_smoking)
    X = df[feats]
    v = violations(X)
    reg = RegistryValidator(registry)
    reg_viol = sum(bool(reg.row_violations(r)) for r in X.to_dict("records"))
    return {
        "rows": int(len(X)),
        "valid_rows_formal": int(is_valid(X).sum()),
        "rows_with_registry_violation": int(reg_viol),
        "classify_counts_K1_K3": {k: int(n) for k, n in classify(X).value_counts().items()},
        "free_or_parent_domain_violations": int((~free_domain_ok(X)).sum()),
        "violations_by_rule": {k: int(n) for k, n in v.sum().items() if n > 0},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="reports/g1")
    ap.add_argument("--processed", default="data/processed")
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs/protocol_v1.yaml").read_text())
    raw_dir, out, proc = Path(a.raw), Path(a.out), Path(a.processed)
    out.mkdir(parents=True, exist_ok=True)
    proc.mkdir(parents=True, exist_ok=True)
    registry = ROOT / cfg["knowledge"]["registry"]
    summary: dict = {"protocol_version": cfg["protocol_version"], "files": {}, "cycles": {}}

    for cyc, (folder, suf) in D.CYCLES.items():
        for name in D.FILES:
            p = next(pp for pp in [raw_dir / folder / f"{name}{suf}.xpt", raw_dir / folder / f"{name}{suf}.XPT"] if pp.exists())
            summary["files"][p.name] = {"sha256": D.sha256(p), "bytes": p.stat().st_size}
        raw = D.load_raw(raw_dir, cyc)
        res: dict = {"missing_required_vars": {f: [v for v in vs if v not in raw[f]] for f, vs in REQUIRED_VARS.items()}}
        res["raw_rows"] = {f: int(len(df)) for f, df in raw.items()}
        res["exact_zero_cells_after_fix"] = {f: int((df.select_dtypes(include="number") == 0).sum().sum()) for f, df in raw.items()}

        paq_only = D.build_cohort(raw, use_smoking=False, dbp_zero_as_missing=cfg["label"]["dbp_zero_as_missing"])
        full = D.build_cohort(raw, use_smoking=True, dbp_zero_as_missing=cfg["label"]["dbp_zero_as_missing"])
        legacy = D.build_cohort(raw, use_smoking=False, dbp_zero_as_missing=False)  # repo-cũ comparable
        preg = D.build_cohort(raw, use_smoking=True, exclude_pregnant=True)

        for tag, c in [("paq_only", paq_only), ("full", full)]:
            pd.DataFrame(c.log).to_csv(out / f"exclusion_log_{cyc}_{tag}.csv", index=False)
            c.data.to_csv(proc / f"cohort_{cyc}_{tag}.csv.gz", index=False)
        res["paq_only"] = cohort_stats(paq_only, False)
        res["full"] = cohort_stats(full, True)
        res["legacy_comparable_n_pos"] = [int(len(legacy.data)), int(legacy.data["y"].sum())]
        res["pregnant_excluded_sensitivity_n"] = int(len(preg.data))
        res["rule_check_paq_only"] = rule_check(paq_only.data, False, registry)
        res["rule_check_full"] = rule_check(full.data, True, registry)

        sa = smq_audit(raw, set(paq_only.data["SEQN"]))
        sa["crosstab"].to_csv(out / f"smq_crosstab_{cyc}.csv", index=False)
        sa.pop("crosstab")
        res["smq_audit"] = sa
        res["S"] = {
            "S1_unexplained_share_le_1pct": sa["unexplained_share"] <= 0.01,
            "S2_share_of_base": sa["s2_rows"] / max(sa["n"], 1),
            "S2_le_2pct": sa["s2_rows"] / max(sa["n"], 1) <= 0.02,
            "S3_smd650_na_share": res["full"]["smd650_structural_na_share"],
            "S3_in_20_95": 0.20 <= res["full"]["smd650_structural_na_share"] <= 0.95,
            "S5_reduction": 1 - res["full"]["n"] / res["paq_only"]["n"],
            "S5_le_5pct": (1 - res["full"]["n"] / res["paq_only"]["n"]) <= 0.05,
        }
        summary["cycles"][cyc] = res

    # S4: same codes across cycles
    v = {c: summary["cycles"][c]["smq_audit"]["values"] for c in D.CYCLES}
    keys = lambda d: {k for k in d if k != "NaN"}  # noqa: E731
    summary["S4_same_codes"] = {
        "SMQ020": sorted(keys(v["J"]["SMQ020"]) | keys(v["I"]["SMQ020"])),
        "SMQ040": sorted(keys(v["J"]["SMQ040"]) | keys(v["I"]["SMQ040"])),
        "pass": keys(v["J"]["SMQ020"]) <= {"1.0", "2.0", "7.0", "9.0"} and keys(v["I"]["SMQ020"]) <= {"1.0", "2.0", "7.0", "9.0"}
        and keys(v["J"]["SMQ040"]) <= {"1.0", "2.0", "3.0", "7.0", "9.0"} and keys(v["I"]["SMQ040"]) <= {"1.0", "2.0", "3.0", "7.0", "9.0"},
    }
    (out / "g1_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
