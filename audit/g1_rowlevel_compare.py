"""Row-level comparison of SEQN and label between the G1 pipeline and the independent audit (no sk_dice import).

python audit/g1_rowlevel_compare.py --raw data/raw --processed data/processed --out reports/g1_audit
Compares, per cycle and cohort (full, paq_only): SEQN sets, y per SEQN, and the smoking status per SEQN.
Exit code 1 if any mismatch.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from g1_independent_audit import cohort  # noqa: E402  (independent pyreadstat pipeline)


def compare(ind: pd.DataFrame, pipe: pd.DataFrame, smoking: bool) -> dict:
    a = ind[["SEQN", "y"] + (["SMK"] if smoking else [])].copy()
    a["SEQN"] = a["SEQN"].astype(int)
    b = pipe[["SEQN", "y"] + (["SMK_STATUS"] if smoking else [])].copy()
    b["SEQN"] = b["SEQN"].astype(int)
    sa, sb = set(a["SEQN"]), set(b["SEQN"])
    j = a.merge(b, on="SEQN", suffixes=("_ind", "_pipe"))
    out = {"n_independent": len(a), "n_pipeline": len(b), "duplicate_seqn_pipeline": int(b["SEQN"].duplicated().sum()),
           "only_in_independent": sorted(sa - sb)[:20], "n_only_in_independent": len(sa - sb),
           "only_in_pipeline": sorted(sb - sa)[:20], "n_only_in_pipeline": len(sb - sa),
           "n_joined": len(j), "label_mismatch": int((j["y_ind"].astype(int) != j["y_pipe"].astype(int)).sum())}
    if smoking:
        out["smk_status_mismatch"] = int((j["SMK"].astype(int) != j["SMK_STATUS"].astype(int)).sum())
    out["match"] = (out["n_only_in_independent"] == 0 and out["n_only_in_pipeline"] == 0 and out["label_mismatch"] == 0
                    and out["duplicate_seqn_pipeline"] == 0 and out.get("smk_status_mismatch", 0) == 0)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--processed", default="data/processed")
    ap.add_argument("--out", default="reports/g1_audit")
    a = ap.parse_args()
    res = {}
    for cyc in ("J", "I"):
        for tag, smoking in (("full", True), ("paq_only", False)):
            ind = cohort(a.raw, cyc, smoking=smoking)
            pipe = pd.read_csv(Path(a.processed) / f"cohort_{cyc}_{tag}.csv.gz")
            res[f"{cyc}_{tag}"] = compare(ind, pipe, smoking)
    res["all_match"] = all(v["match"] for v in res.values() if isinstance(v, dict))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "rowlevel_compare.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["all_match"] else 1)


if __name__ == "__main__":
    main()
