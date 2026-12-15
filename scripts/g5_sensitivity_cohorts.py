"""G5 sensitivity cohorts (03 §G5): exclude pregnant women; keep DBP = 0 as a valid reading. Cycle J, SMOKING on.

python scripts/g5_sensitivity_cohorts.py --raw data/raw --processed data/processed
Writes cohort_J_nopreg.csv.gz and cohort_J_dbp0keep.csv.gz (+ exclusion logs in reports/g5/).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sk_dice import data as D  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--processed", default="data/processed")
    ap.add_argument("--out", default="reports/g5")
    a = ap.parse_args()
    raw = D.load_raw(Path(a.raw), "J")
    out, proc = Path(a.out), Path(a.processed)
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for tag, kw in (("nopreg", dict(exclude_pregnant=True)), ("dbp0keep", dict(dbp_zero_as_missing=False))):
        c = D.build_cohort(raw, use_smoking=True, **kw)
        c.data.to_csv(proc / f"cohort_J_{tag}.csv.gz", index=False)
        pd.DataFrame(c.log).to_csv(out / f"exclusion_log_J_{tag}.csv", index=False)
        res[tag] = {"n": len(c.data), "n_pos": int(c.data["y"].sum())}
    (out / "sensitivity_cohorts.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
