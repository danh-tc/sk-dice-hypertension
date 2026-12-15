"""G2 step 1-2: train the 30 models of a cycle and freeze query IDs (protocol v1.0 §5, §6.2).

python scripts/g2_train.py --cycle J --processed data/processed --out outputs/g2
Writes <out>/<cycle>/: models/<clf>_<enc>_<seed>.joblib, model_metrics.csv, splits.csv.gz,
queries.csv (frozen: refuses to overwrite), manifest.json (config sha, data sha, git hash, pip freeze).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sk_dice import models  # noqa: E402
from sk_dice.schema import canonical_features, children  # noqa: E402

ENCODINGS = ("zero", "median", "nan")
CLFS = ("rf", "xgb")


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_hash() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cycle", default="J")
    ap.add_argument("--processed", default="data/processed")
    ap.add_argument("--out", default="outputs/g2")
    ap.add_argument("--config", default=str(ROOT / "configs/protocol_v1.yaml"))
    ap.add_argument("--paq-only", action="store_true", help="only if SMOKING were HOLD at G1 (it is GO)")
    ap.add_argument("--tag", default=None, help="cohort file tag (default full / paq_only); G5 sensitivity: nopreg, dbp0keep")
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config))
    use_smoking = not a.paq_only
    tag = a.tag or ("full" if use_smoking else "paq_only")
    data_path = Path(a.processed) / f"cohort_{a.cycle}_{tag}.csv.gz"
    df = pd.read_csv(data_path)
    F, C = canonical_features(use_smoking), children(use_smoking)
    bad = [f for f in F if any(f.startswith(p) for p in cfg["features"]["forbidden_prefixes"])]
    assert not bad, bad

    out = Path(a.out) / a.cycle
    (out / "models").mkdir(parents=True, exist_ok=True)
    qpath = out / "queries.csv"
    if qpath.exists():
        sys.exit(f"{qpath} exists: queries are frozen; use a new --out to start a new run")

    rows, splits, preds = [], [], {}
    seeds = cfg["seeds"]
    for seed in seeds:
        tr, te = models.split(df, seed, cfg["split"]["test_size"])
        splits += [{"seed": seed, "SEQN": int(df.loc[i, "SEQN"]), "part": "train"} for i in tr]
        splits += [{"seed": seed, "SEQN": int(df.loc[i, "SEQN"]), "part": "test"} for i in te]
        train, test = df.loc[tr], df.loc[te]
        for clf in CLFS:
            for enc in ENCODINGS:
                f = models.fit(clf, enc, seed, train, F, C, cfg["classifiers"])
                m = models.metrics(f, test, F)
                m.update(cycle=a.cycle, clf=clf, encoding=enc, seed=seed, n_train=len(train),
                         prevalence_train=float(train["y"].mean()))
                rows.append(m)
                joblib.dump({"fitted": f, "train_index": tr, "test_index": te, "features": F, "children": C,
                             "use_smoking": use_smoking}, out / "models" / f"{clf}_{enc}_{seed}.joblib")
                preds[(clf, enc, seed)] = pd.Series(f.proba(test[F]) >= cfg["threshold"], index=test["SEQN"].values)
                print(f"{clf} {enc} {seed} AUROC={m['auroc']:.3f}", flush=True)
    mm = pd.DataFrame(rows)
    mm.to_csv(out / "model_metrics.csv", index=False)
    pd.DataFrame(splits).to_csv(out / "splits.csv.gz", index=False)

    # ---- queries: positive under all three encodings of the same (clf, seed); cap 200; RNG by seed ----
    cap = cfg["queries"]["cap_per_cycle_classifier_seed"]
    q = []
    for seed in seeds:
        for clf in CLFS:
            s = pd.concat([preds[(clf, e, seed)] for e in ENCODINGS], axis=1).all(axis=1)
            pos = np.sort(s.index[s.values].to_numpy())
            rng = np.random.default_rng(seed)
            pick = rng.choice(pos, size=min(cap, len(pos)), replace=False) if len(pos) else pos
            q += [{"cycle": a.cycle, "clf": clf, "seed": seed, "order": i, "SEQN": int(v), "n_eligible": len(pos)}
                  for i, v in enumerate(pick)]
    pd.DataFrame(q).to_csv(qpath, index=False)

    try:
        freeze = subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True)
    except Exception:
        freeze = ""
    manifest = {"cycle": a.cycle, "use_smoking": use_smoking, "data": str(data_path), "data_sha256": sha(data_path),
                "config_sha256": sha(a.config), "git": git_hash(), "python": sys.version, "pip_freeze": freeze.splitlines(),
                "n_cohort": len(df), "n_queries": len(q), "queries_sha256": sha(qpath),
                "auroc_min": float(mm["auroc"].min()), "auroc_floor": cfg["gates"]["g2_auroc_floor"]}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: manifest[k] for k in ("n_cohort", "n_queries", "auroc_min", "queries_sha256")}, indent=2))


if __name__ == "__main__":
    main()
