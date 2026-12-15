"""G2 step 3: run the DiCE generators on the frozen queries through BudgetLedger, in parallel.

python scripts/g2_generate.py --run outputs/g2/J --workers 12            # full
python scripts/g2_generate.py --run outputs/g2/J --workers 12 --smoke    # seed 42, 10 queries/cell
Each task = (clf, encoding, seed, generator, chunk of queries); results go to
<run>/<smoke|full>/<generator>/<clf>_<enc>_<seed>_c<k>.pkl.gz; existing files are skipped (resume).
Refuses to run if the config sha differs from the manifest (config changed).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import gzip  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
from pathlib import Path  # noqa: E402

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sk_dice.cf_eval import summarize  # noqa: E402
from sk_dice.generators import ALL_GENERATORS, GENERATORS, SK_GENERATORS, DiceRunner  # noqa: E402
from sk_dice.models import set_single_thread  # noqa: E402
from sk_dice.space import Space  # noqa: E402

KEEP_LOG = ("dice_random", "dice_genetic") + SK_GENERATORS  # G3 mechanism metrics (00 §7.2); G4 validity checks
CHUNK = 25

_CACHE: dict = {}


def _load(run: str, processed: str, clf: str, enc: str, seed: int, gen: str, cap: int):
    key = (clf, enc, seed, gen, cap)
    if key not in _CACHE:
        _CACHE.clear()
        b = joblib.load(Path(run) / "models" / f"{clf}_{enc}_{seed}.joblib")
        man = json.loads((Path(run) / "manifest.json").read_text())
        df = pd.read_csv(man["data"]) if Path(man["data"]).exists() else pd.read_csv(
            Path(processed) / Path(man["data"]).name)
        train, test = df.loc[b["train_index"]], df.loc[b["test_index"]]
        f = b["fitted"]
        set_single_thread(f.model)
        sp = Space(b["use_smoking"], train)
        runner = DiceRunner(f, sp, train, gen, cap)
        _CACHE[key] = (runner, sp, test.set_index("SEQN"))
    return _CACHE[key]


def task(run, processed, clf, enc, seed, gen, cap, seqns, path, keep_all=False):
    runner, sp, test = _load(run, processed, clf, enc, seed, gen, cap)
    recs, t0 = [], time.time()
    for s in seqns:
        x = test.loc[s, sp.features].to_numpy(float)
        out = runner.run(x, seed * 1_000_000 + int(s))
        r = summarize(sp, x, out)
        r.update(clf=clf, encoding=enc, seed=seed, generator=gen, SEQN=int(s), query=x)
        if keep_all or gen in KEEP_LOG:
            r["log_X"] = out["ledger"].log_X.astype(np.float32)
            r["log_p"] = out["ledger"].log_p.astype(np.float32)
        recs.append(r)
    payload = {"records": recs, "setup_rows_model": runner.setup_rows_model}
    tmp = Path(str(path) + ".tmp")
    with gzip.open(tmp, "wb", compresslevel=3) as fh:
        pickle.dump(payload, fh, protocol=pickle.HIGHEST_PROTOCOL)
    tmp.rename(path)
    return str(path), len(recs), time.time() - t0, sum(r["status"] != "ok" for r in recs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="outputs/g2/J")
    ap.add_argument("--processed", default="data/processed")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--generators", nargs="+", default=list(GENERATORS), choices=list(ALL_GENERATORS))
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--cap", type=int, default=None, help="budget B (default: primary cap from config)")
    ap.add_argument("--mode", default=None, help="output subdir (default full/smoke); G5 uses g5_B<cap>")
    ap.add_argument("--keep-all-logs", action="store_true", help="store candidate logs for every generator (G5)")
    ap.add_argument("--config", default=str(ROOT / "configs/protocol_v1.yaml"))
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    man = json.loads((Path(a.run) / "manifest.json").read_text())
    if hashlib.sha256(Path(a.config).read_bytes()).hexdigest() != man["config_sha256"]:
        sys.exit("config changed since training/query freeze: refusing to run")
    q = pd.read_csv(Path(a.run) / "queries.csv")
    if hashlib.sha256((Path(a.run) / "queries.csv").read_bytes()).hexdigest() != man["queries_sha256"]:
        sys.exit("queries.csv changed after freeze: refusing to run")
    cap = a.cap or cfg["generation"]["budget"]["primary_cap"]
    if a.cap is not None and a.cap not in cfg["generation"]["budget"]["curve_caps"]:
        sys.exit(f"cap {a.cap} not in frozen curve_caps {cfg['generation']['budget']['curve_caps']}")
    mode = a.mode or ("smoke" if a.smoke else "full")
    if mode in ("full",) and a.cap not in (None, cfg["generation"]["budget"]["primary_cap"]):
        sys.exit("mode 'full' is reserved for the primary cap")
    if a.smoke:
        q = q[q["seed"] == 42].groupby(["clf", "seed"]).head(10)
    tasks = []
    for gen in a.generators:
        d = Path(a.run) / mode / gen
        d.mkdir(parents=True, exist_ok=True)
        for (clf, seed), g in q.groupby(["clf", "seed"]):
            seqns = g.sort_values("order")["SEQN"].tolist()
            for enc in ("zero", "median", "nan"):
                for k in range(0, len(seqns), CHUNK):
                    p = d / f"{clf}_{enc}_{seed}_c{k // CHUNK:02d}.pkl.gz"
                    if not p.exists():
                        tasks.append((a.run, a.processed, clf, enc, int(seed), gen, cap, seqns[k:k + CHUNK], p, a.keep_all_logs))
    # genetic is the slowest: schedule first for better load balance
    tasks.sort(key=lambda t: (not t[5].startswith("dice_genetic"), t[1], t[2], t[3]))
    print(f"{len(tasks)} tasks, {a.workers} workers, mode={mode}", flush=True)
    t0, done, errs = time.time(), 0, 0
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(task, *t) for t in tasks]
        for fu in as_completed(futs):
            path, n, sec, ne = fu.result()
            done += 1
            errs += ne
            if done % 10 == 0 or done == len(tasks):
                print(f"[{done}/{len(tasks)}] {time.time() - t0:.0f}s elapsed, last {Path(path).name} {n}q {sec:.1f}s, "
                      f"non-ok so far {errs}", flush=True)
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
