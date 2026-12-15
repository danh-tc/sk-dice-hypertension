"""G6: cross-cycle replication on NHANES 2015-2016 (I) — 00 §4.1, §10.5; 03 §G6.

Frozen pipeline, models retrained on I, same generators at B = 1600 (no budget curves / ablation on I; GeCo dropped,
DEVIATIONS #3). Run after:
  python scripts/g2_train.py --cycle I --out outputs/g2
  python scripts/g2_generate.py --run outputs/g2/I --workers 12 \
      --generators dice_random dice_genetic dice_random_m dice_filter sk_dice
  python scripts/g6_query_keys.py --run outputs/g2/I --out reports/g6/query_keys_I.csv
  python scripts/g3_analyze.py --run outputs/g2/I --out reports/g6/g3_I --big-out outputs/g3/I --workers 12
then:
  python scripts/g6_analyze.py --run outputs/g2/I --g3 reports/g6/g3_I --j-g3 reports/g3 --j-g5 reports/g5 --out reports/g6
Writes: cells_I.csv, E2_I.csv, secondary_I.csv (sk-filter, post-hoc), cosuccess_I.csv, E1_J_vs_I.csv, E2_J_vs_I.csv,
g6_summary.json (replication level per the frozen rule).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import pandas as pd  # noqa: E402
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from sk_dice import stats  # noqa: E402
import g5_analyze as G5  # noqa: E402

SOURCES = [("full", g, 1600) for g in ("dice_random", "dice_genetic", "dice_random_m", "dice_filter", "sk_dice")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="outputs/g2/I")
    ap.add_argument("--g3", default="reports/g6/g3_I")
    ap.add_argument("--j-g3", default="reports/g3")
    ap.add_argument("--j-g5", default="reports/g5")
    ap.add_argument("--out", default="reports/g6")
    ap.add_argument("--big-out", default="outputs/g6/I")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--processed", default="data/processed")
    ap.add_argument("--boot", type=int, default=None)
    ap.add_argument("--config", default=str(ROOT / "configs/protocol_v1.yaml"))
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    run, out, big = Path(a.run), Path(a.out), Path(a.big_out)
    out.mkdir(parents=True, exist_ok=True)
    big.mkdir(parents=True, exist_ok=True)
    Bboot = a.boot or cfg["statistics"]["ci"]["reps"]
    sim = stats.bonferroni_level(cfg["statistics"]["simultaneous_ci"]["cells"])
    levels = (0.95, sim)
    delta = cfg["statistics"]["interpretation_band_delta"]
    rho = cfg["statistics"]["practical_relevance_rho"]
    man = json.loads((run / "manifest.json").read_text())
    data = man["data"] if Path(man["data"]).exists() else str(Path(a.processed) / Path(man["data"]).name)

    D, _, _ = G5.run_models(run, data, cfg, SOURCES, False, a.workers)
    D.to_csv(big / "per_query.csv.gz", index=False)
    qs = pd.read_csv(run / "queries.csv")
    summary = {"cycle": man["cycle"], "n_cohort": man["n_cohort"], "n_queries_per_encoding": len(qs),
               "queries_by_clf": qs.groupby("clf").agg(n=("SEQN", "size"), participants=("SEQN", "nunique")).to_dict("index"),
               "auroc_min": man["auroc_min"], "queries_sha256": man["queries_sha256"], "bootstrap_reps": Bboot,
               "simultaneous_level": sim, "delta": delta, "rho": rho,
               "runtime_errors": int((D["status"] == "error").sum()),
               "stalled": int((D["status"] == "stalled_after_cap").sum())}
    comp = D.groupby("generator").size()
    summary["complete"] = {g: f"{int(n)}/{len(qs) * 3}" for g, n in comp.items()}

    cells = G5.cell_table(D, Bboot, levels, sim)
    cells.to_csv(out / "cells_I.csv", index=False)

    mets = [("svc", "one", "svc_primary"), ("svc_any", "one", "svc_any"), ("has", "one", "coverage")]
    e2 = pd.DataFrame(G5.paired(D, "sk_dice", "dice_random_m", 1600, mets, levels, Bboot, delta, sim))
    e2.to_csv(out / "E2_I.csv", index=False)
    sec = G5.paired(D, "sk_dice", "dice_filter", 1600, mets, (0.95,), Bboot, delta, sim)
    sec += G5.paired(D, "sk_dice", "dice_filter", 1600, mets, (0.95,), Bboot, delta, sim, cell=False)
    sec += G5.paired(D, "sk_dice", "dice_random_m", 1600, mets, (0.95,), Bboot, delta, sim, cell=False)
    sec += G5.paired(D, "dice_random", "dice_random_m", 1600, [("viol", "has", "violation"), ("off_d", "has", "sdr_off"),
                                                              ("svc", "one", "svc_primary")], (0.95,), Bboot, delta, sim)
    pd.DataFrame(sec).to_csv(out / "secondary_I.csv", index=False)
    cs = G5.cosuccess(D, "sk_dice", "dice_random_m", Bboot) + G5.cosuccess(D, "sk_dice", "dice_filter", Bboot)
    pd.DataFrame(cs).to_csv(out / "cosuccess_I.csv", index=False)

    # ---- replication decision (00 §10.5 / 03 §G6), using the frozen G3 rule computed by g3_analyze on I ----
    g3I = json.loads((Path(a.g3) / "g3_summary.json").read_text())
    # "nan" is an encoding name: only empty fields are missing values, so the label is read as the string "nan"
    rd = lambda p: pd.read_csv(p, keep_default_na=False, na_values=[""])  # noqa: E731
    e1I = rd(Path(a.g3) / "E1_sdr_off.csv")
    e1J = rd(Path(a.j_g3) / "E1_sdr_off.csv")
    k = ["generator", "clf", "encoding"]
    cmp1 = e1J.merge(e1I, on=k, suffixes=("_J", "_I"))
    cmp1.to_csv(out / "E1_J_vs_I.csv", index=False)
    dr = cmp1[cmp1.generator == "dice_random"]
    # direction of the J finding = practically relevant OFF shortcut rate (est >= rho) for dice_random
    same_dir = int((dr["SDR_OFF_est_I"] >= rho).sum())
    decI = g3I["G3_decision"]
    if decI.startswith("GO"):
        level = "Replicated"
    elif same_dir >= 4:
        level = "Partial (directionally consistent)"
    else:
        level = "Not replicated"
    summary.update(G3_decision_I=decI, strong_cells_I=g3I.get("strong_cells_dice_random"),
                   narrowed_cells_I=g3I.get("narrowed_cells"), dice_random_cells_est_ge_rho_I=same_dir,
                   replication_level=level)
    e2J = rd(Path(a.j_g5) / "E2.csv")
    cmp2 = e2J.merge(e2, on=["contrast", "metric", "B", "clf", "encoding"], suffixes=("_J", "_I"))
    cmp2.to_csv(out / "E2_J_vs_I.csv", index=False)
    summary["E2_I_svc_primary"] = {f"{r.clf}_{r.encoding}": f"{r.est:.3f} [{r.lo_sim:.3f}, {r.hi_sim:.3f}] {r.band_sim}"
                                   for r in e2[e2.metric == "svc_primary"].itertuples()}
    skc = cells[(cells.generator == "sk_dice")]
    summary["sk_dice_coverage_min_I"] = float(skc["coverage"].min())
    (out / "g6_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    pd.set_option("display.width", 250)
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
