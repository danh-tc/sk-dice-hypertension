"""G4 engineering checks on real models (03 §G4).

python scripts/g4_check.py --run outputs/g2/J --record-hashes     # before the G4 smoke (refuses to overwrite)
python scripts/g2_generate.py --run outputs/g2/J --smoke --workers 12 --generators sk_dice sk_dice_k1 sk_dice_k12
python scripts/g4_check.py --run outputs/g2/J --verify --out reports/g4
Checks: model file hashes unchanged; 100% of sk_dice evaluated candidates and returned CFs satisfy K1-K3 (and V);
ablations violate only the expected rule types; determinism (re-run of 2 queries per model equals the smoke
records); budget fields present; same raw candidate stream as dice_random_m (one query per model), checked as
common-prefix equality on the batches both generated (stopping points may differ; they are not forced to match).
"""
from __future__ import annotations

import argparse
import functools
import gzip
import hashlib
import json
import pickle
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sk_dice.generators import SK_GENERATORS, DiceRunner  # noqa: E402
from sk_dice.models import set_single_thread  # noqa: E402
from sk_dice.rules import violations  # noqa: E402
from sk_dice.space import Space  # noqa: E402

EXPECTED = {"sk_dice": set(), "sk_dice_k1": {"K2", "K3"}, "sk_dice_k12": {"K3"}}


def hashes(run: Path) -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((run / "models").glob("*.joblib"))}


def load(run: Path, gen: str) -> list[dict]:
    recs = []
    for p in sorted((run / "smoke" / gen).glob("*.pkl.gz")):
        with gzip.open(p, "rb") as fh:
            recs += pickle.load(fh)["records"]
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="outputs/g2/J")
    ap.add_argument("--out", default="reports/g4")
    ap.add_argument("--record-hashes", action="store_true")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    run = Path(a.run)
    hp = run / "models_sha256.json"
    if a.record_hashes:
        if hp.exists():
            sys.exit(f"{hp} exists")
        hp.write_text(json.dumps(hashes(run), indent=2))
        print(f"recorded {len(hashes(run))} model hashes")
        return
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    before = json.loads(hp.read_text())
    now = hashes(run)
    res["model_hashes_unchanged"] = before == now and len(now) == 30
    res["n_models"] = len(now)

    rows = []
    for gen in SK_GENERATORS:
        recs = load(run, gen)
        n_log = n_log_bad = n_out = n_out_bad = 0
        kinds = set()
        for r in recs:
            X = r["log_X"].astype(float)
            if len(X):
                v = violations(pd.DataFrame(np.round(X, 4), columns=list(_features(run))))
                bad = v.any(axis=1).to_numpy()
                n_log += len(X)
                n_log_bad += int(bad.sum())
                kinds |= {c.split("|")[1] for c in v.columns if v[c].any()}
            S = r["verified_states"]
            if len(S):
                vo = violations(pd.DataFrame(S, columns=list(_features(run)))).any(axis=1).to_numpy()
                n_out += len(S)
                n_out_bad += int(vo.sum())
        st = pd.Series([r["status"] for r in recs]).value_counts().to_dict()
        rows.append({"generator": gen, "n_queries": len(recs), "status": json.dumps(st),
                     "n_logged_candidates": n_log, "n_logged_violating": n_log_bad,
                     "n_verified_outputs": n_out, "n_outputs_violating": n_out_bad,
                     "violated_rule_types": ",".join(sorted(kinds)) or "-",
                     "only_expected_types": kinds <= EXPECTED[gen],
                     "coverage": float(np.mean([r["has_cf"] for r in recs])) if recs else np.nan,
                     "used_mean": float(np.mean([r["used"] for r in recs])) if recs else np.nan,
                     "unverified_outputs": int(sum(r["unverified_outputs"] for r in recs))})
    tab = pd.DataFrame(rows)
    tab.to_csv(out / "g4_smoke_validity.csv", index=False)
    sk = tab[tab.generator == "sk_dice"].iloc[0]
    res["sk_dice_100pct_K1_K3"] = bool(sk["n_logged_violating"] == 0 and sk["n_outputs_violating"] == 0)
    res["ablations_expected_rule_types"] = bool(tab["only_expected_types"].all())

    # determinism + same raw stream vs dice_random_m, on real models
    recs = load(run, "sk_dice")
    man = json.loads((run / "manifest.json").read_text())
    df = pd.read_csv(man["data"])
    det_ok, stream_ok, n_det = True, True, 0
    by_model = {}
    for r in recs:
        by_model.setdefault((r["clf"], r["encoding"], r["seed"]), []).append(r)
    for (clf, enc, seed), rs in by_model.items():
        b = joblib.load(run / "models" / f"{clf}_{enc}_{seed}.joblib")
        f = b["fitted"]
        set_single_thread(f.model)
        train = df.loc[b["train_index"]]
        sp = Space(b["use_smoking"], train)
        R = DiceRunner(f, sp, train, "sk_dice", 1600)
        for r in rs[:2]:
            o = R.run(r["query"], seed * 1_000_000 + r["SEQN"])
            same = (np.array_equal(o["states"][o["ledger"].verified(o["states"])], r["verified_states"])
                    and np.array_equal(o["ledger"].log_X.astype(np.float32), r["log_X"]))
            det_ok &= bool(same)
            n_det += 1
        # raw stream equality with dice_random_m on the first query
        raw = {}
        for g in ("dice_random_m", "sk_dice"):
            Rg = DiceRunner(f, sp, train, g, 1600)
            w, orig, batches = Rg.wrapper, Rg.wrapper.predict_proba, []

            def pp(X, _o=orig, _b=batches, _w=w):
                _b.append(_w._X(X).copy())
                return _o(X)

            w.predict_proba = pp
            Rg.run(rs[0]["query"], seed * 1_000_000 + rs[0]["SEQN"])
            raw[g] = batches
        n = min(len(raw["dice_random_m"]), len(raw["sk_dice"])) - 1
        stream_ok &= all(np.array_equal(x, y) for x, y in zip(raw["dice_random_m"][:max(n, 1)], raw["sk_dice"][:max(n, 1)]))
    res["deterministic_reruns"] = n_det
    res["deterministic"] = bool(det_ok)
    res["same_raw_stream_as_dice_random_m"] = bool(stream_ok)
    res["engineering_GO"] = all(res[k] for k in ("model_hashes_unchanged", "sk_dice_100pct_K1_K3",
                                                  "ablations_expected_rule_types", "deterministic",
                                                  "same_raw_stream_as_dice_random_m"))
    (out / "g4_checks.json").write_text(json.dumps(res, indent=2))
    pd.set_option("display.width", 250)
    print(json.dumps(res, indent=2))
    print(tab.to_string())


@functools.lru_cache(maxsize=None)
def _features(run: Path):
    b = joblib.load(next((run / "models").glob("*.joblib")))
    return tuple(b["features"])


if __name__ == "__main__":
    main()
