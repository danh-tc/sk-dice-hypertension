"""Exact query-key completeness and duplicate check (pre-G6, author request 2026-12-15).

python scripts/g6_query_keys.py --run outputs/g2/I [--run outputs/g2/J] --out reports/g6/query_keys_I.csv
For every <run>/<mode>/<generator>/ directory and every model (clf, encoding, seed), the multiset of record keys
(clf, seed, SEQN) must equal the frozen queries.csv keys for that (clf, seed) exactly: no missing, no extra,
no duplicate. Model and generator are read from each record's metadata and must match the file name and directory. queries.csv itself must have unique (cycle, clf, seed, SEQN) and unique (clf, seed, order).
Read-only; exits 1 on any failure.
"""
from __future__ import annotations

import argparse
import gzip
import json
import pickle
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd


def check_dir(d: str, qkeys: dict) -> list[dict]:
    d = Path(d)
    by_model: dict[tuple, Counter] = {}
    meta_bad: Counter = Counter()
    for p in sorted(d.glob("*_c*.pkl.gz")):
        fclf, fenc, fseed = p.name.split("_")[:3]
        with gzip.open(p, "rb") as fh:
            recs = pickle.load(fh)["records"]
        for r in recs:
            # the model is identified by the metadata stored in each record; the file name must agree with it
            key = (str(r["clf"]), str(r["encoding"]), int(r["seed"]))
            if key != (fclf, fenc, int(fseed)) or str(r["generator"]) != d.name:
                meta_bad[key] += 1
            by_model.setdefault(key, Counter())[int(r["SEQN"])] += 1
    rows = []
    for (clf, seed), keys in qkeys.items():
        for enc in ("zero", "median", "nan"):
            got = by_model.get((clf, enc, seed), Counter())
            exp = Counter(keys)
            rows.append({"mode": d.parent.name, "generator": d.name, "clf": clf, "encoding": enc, "seed": seed,
                         "expected": sum(exp.values()), "found": sum(got.values()),
                         "missing": sum((exp - got).values()), "extra": sum((got - exp).values()),
                         "duplicates": sum(v - 1 for v in got.values() if v > 1),
                         "metadata_mismatch": meta_bad.get((clf, enc, seed), 0)})
    extra_models = [k for k in by_model if (k[0], k[2]) not in qkeys]
    if extra_models:
        rows.append({"mode": d.parent.name, "generator": d.name, "clf": "unexpected_model", "encoding": str(extra_models),
                     "seed": -1, "expected": 0, "found": 1, "missing": 0, "extra": 1, "duplicates": 0,
                     "metadata_mismatch": 0})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()
    rows, qrows = [], []
    for run in map(Path, a.run):
        qs = pd.read_csv(run / "queries.csv")
        qrows.append({"run": str(run), "n": len(qs),
                      "dup_keys": int(qs.duplicated(["cycle", "clf", "seed", "SEQN"]).sum()),
                      "dup_order": int(qs.duplicated(["clf", "seed", "order"]).sum())})
        qkeys = {(c, int(s)): g["SEQN"].astype(int).tolist() for (c, s), g in qs.groupby(["clf", "seed"])}
        dirs = [str(p) for p in sorted(run.glob("*/*")) if p.is_dir() and any(p.glob("*_c*.pkl.gz"))
                and p.parent.name != "smoke"]
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for r in ex.map(check_dir, dirs, [qkeys] * len(dirs)):
                rows += [dict(run=str(run), **x) for x in r]
    df = pd.DataFrame(rows)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    agg = df.groupby(["run", "mode", "generator"]).agg(models=("seed", "size"), expected=("expected", "sum"),
                                                       found=("found", "sum"), missing=("missing", "sum"),
                                                       extra=("extra", "sum"), duplicates=("duplicates", "sum"),
                                                       metadata_mismatch=("metadata_mismatch", "sum")).reset_index()
    ok = bool((df[["missing", "extra", "duplicates", "metadata_mismatch"]].sum().sum() == 0) and all(q["dup_keys"] == 0 and q["dup_order"] == 0
                                                                               for q in qrows))
    res = {"queries": qrows, "all_exact": ok}
    out.with_suffix(".json").write_text(json.dumps(res, indent=2))
    pd.set_option("display.width", 200)
    print(agg.to_string(index=False))
    print(json.dumps(res, indent=2))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
