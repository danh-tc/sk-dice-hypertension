"""G5: comparative evaluation, ablation, budget curves, diagnostics, sensitivities (J) — 03 §G5, 00 §6.3, §8, §10.4.

python scripts/g5_analyze.py --run outputs/g2/J --out reports/g5 --workers 12 \
    [--sens nopreg=outputs/g5_sens/nopreg/J --sens dbp0keep=outputs/g5_sens/dbp0keep/J]
Inputs (no retraining, no tuning):
  <run>/full/{dice_random,dice_genetic,dice_random_m,dice_filter}        G2, B = 1600
  <run>/g5_B1600/{dice_random_m,dice_filter,sk_dice,sk_dice_k1,sk_dice_k12,dice_genetic_patched}
  <run>/g5_B400/, <run>/g5_B100/ {dice_random_m,dice_filter,sk_dice}
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import gzip  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sk_dice import knn, shortcut, stats  # noqa: E402
from sk_dice.models import set_single_thread  # noqa: E402
from sk_dice.rules import activation, classify, is_valid, observed_domains  # noqa: E402
from sk_dice.schema import NA, PAQ_GROUPS  # noqa: E402
from sk_dice.space import Space  # noqa: E402

ENCS = ("zero", "median", "nan")
MAIN_SOURCES = ([("full", g, 1600) for g in ("dice_random", "dice_genetic")]
                + [("full", g, 1600) for g in ("dice_random_m", "dice_filter")]  # G2 copies, for the regen check
                + [("g5_B1600", g, 1600) for g in ("dice_random_m", "dice_filter", "sk_dice", "sk_dice_k1",
                                                    "sk_dice_k12", "dice_genetic_patched")]
                + [(f"g5_B{b}", g, b) for b in (100, 400) for g in ("dice_random_m", "dice_filter", "sk_dice")])
SENS_SOURCES = [("full", g, 1600) for g in ("dice_random", "dice_genetic", "dice_random_m", "dice_filter", "sk_dice")]
DEP_GENS = {"dice_random", "dice_genetic", "dice_random_m", "dice_genetic_patched", "sk_dice_k1", "sk_dice_k12",
            "sk_dice", "dice_filter"}
KNN_GENS = {"dice_random_m", "dice_filter", "sk_dice"}
DIAG_GENS = {"dice_random_m", "dice_filter", "sk_dice", "sk_dice_k1", "sk_dice_k12"}


def _load(run: Path, d: str, gen: str, clf: str, enc: str, seed: int) -> list[dict]:
    recs = []
    for p in sorted((run / d / gen).glob(f"{clf}_{enc}_{seed}_c*.pkl.gz")):
        with gzip.open(p, "rb") as fh:
            recs += pickle.load(fh)["records"]
    return recs


def per_model(run: str, data_path: str, clf: str, enc: str, seed: int, sources, main: bool) -> dict:
    run = Path(run)
    b = joblib.load(run / "models" / f"{clf}_{enc}_{seed}.joblib")
    f = b["fitted"]
    set_single_thread(f.model)
    F, C = b["features"], b["children"]
    df = pd.read_csv(data_path)
    train, test = df.loc[b["train_index"]], df.loc[b["test_index"]]
    sp = Space(b["use_smoking"], train)
    k3obs = observed_domains(train, C)
    rows, diag, regen = [], [], []
    tau = None
    if main:
        Etr = f.encoder.transform(train[F]).to_numpy(float)
        rngE = knn.encoded_ranges(Etr)
        tau = float(np.quantile(knn.d_knn(f.encoder.transform(test[F]).to_numpy(float), Etr, rngE, ks=(5,))[5], 0.95))
    g2_cache = {}
    for d, gen, B in sources:
        recs = _load(run, d, gen, clf, enc, seed)
        if d == "full" and gen in ("dice_random_m", "dice_filter") and main:
            g2_cache[gen] = {r["SEQN"]: r for r in recs}
            continue
        prim = [r["primary"] for r in recs if r["has_cf"]]
        depd = None
        if prim and gen in DEP_GENS:
            P = pd.DataFrame(prim, columns=F)
            depd = shortcut.dependence(f, P)
            depd["vtype"] = classify(P).to_numpy()
            depd["valid_obs"] = is_valid(P, k3obs).to_numpy()
            if main and gen in KNN_GENS and B == 1600:
                depd["knn"] = knn.d_knn(f.encoder.transform(P, "child").to_numpy(float), Etr, rngE, ks=(5,))[5]
        i = 0
        for r in recs:
            row = {"generator": gen, "B": B, "src": d, "clf": clf, "encoding": enc, "seed": seed, "SEQN": r["SEQN"],
                   "status": r["status"], "has_cf": bool(r["has_cf"]), "primary_valid": r["primary_valid"],
                   "any_valid": r["any_valid"], "primary_l1": r["primary_l1"], "primary_groups": r["primary_groups"],
                   "used": r["used"], "exhausted": r["exhausted"], "unverified": r["unverified_outputs"],
                   "rejected": r["rejected"], "incumbent_l1": r["incumbent_l1"], "sem_incumbent_l1": r["sem_incumbent_l1"]}
            V = r["verified_states"]
            row["any_valid_obs"] = bool(is_valid(pd.DataFrame(V, columns=F), k3obs).any()) if len(V) else None
            if r["has_cf"] and depd is not None:
                dr = depd.iloc[i]
                i += 1
                row.update(OFF=bool(dr["OFF"]), OFF_dep=bool(dr["OFF_dep"]), vtype=dr["vtype"],
                           primary_valid_obs=bool(dr["valid_obs"]))
                if "knn" in depd:
                    row["knn"] = float(dr["knn"])
                    row["knn_flag"] = bool(dr["knn"] > tau)
            rows.append(row)
            # regenerated dice_random_m / dice_filter vs G2 (query level)
            if main and d == "g5_B1600" and gen in g2_cache and r["SEQN"] in g2_cache[gen]:
                o = g2_cache[gen][r["SEQN"]]
                same = (r["used"] == o["used"] and r["rejected"] == o["rejected"] and r["has_cf"] == o["has_cf"]
                        and np.array_equal(r["verified_states"], o["verified_states"])
                        and (not r["has_cf"] or np.array_equal(r["primary"], o["primary"])))
                regen.append({"generator": gen, "clf": clf, "encoding": enc, "seed": seed, "SEQN": r["SEQN"],
                              "identical": bool(same)})
            # distribution diagnostics on evaluated candidates (00 §6.3), B = 1600 matched generators
            if main and B == 1600 and gen in DIAG_GENS and r.get("log_X") is not None and len(r["log_X"]):
                X = np.round(r["log_X"].astype(float), 4)
                Xd = pd.DataFrame(X, columns=F)
                q = np.asarray(r["query"], float)
                ent = {"generator": gen, "clf": clf, "encoding": enc, "seed": seed, "SEQN": r["SEQN"],
                       "n_cand": len(X), "n_unique": len({x.tobytes() for x in X}),
                       "groups_changed_sum": float(sp.n_groups_changed(q, X).sum())}
                for g, (p, dd, m) in PAQ_GROUPS.items():
                    ent[f"parent1_{g}"] = int((Xd[p] == 1).sum())
                act = activation(Xd)
                for c in C:
                    vals = Xd.loc[act[c] & (Xd[c] != NA), c].to_numpy(np.float32)
                    ent[f"vals_{c}"] = vals
                diag.append(ent)
    return {"rows": pd.DataFrame(rows), "diag": diag, "regen": pd.DataFrame(regen)}


def run_models(run: Path, data_path: str, cfg: dict, sources, main: bool, workers: int):
    jobs = [(str(run), data_path, c, e, s, sources, main) for s in cfg["seeds"] for c in ("rf", "xgb") for e in ENCS]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(per_model, *zip(*jobs)))
    D = pd.concat([r["rows"] for r in res], ignore_index=True)
    diag = [d for r in res for d in r["diag"]]
    regen = pd.concat([r["regen"] for r in res if len(r["regen"])], ignore_index=True) if any(
        len(r["regen"]) for r in res) else pd.DataFrame()
    D["one"] = 1.0
    D["has"] = D["has_cf"].astype(float)
    D["svc"] = (D["primary_valid"] == True).astype(float)  # noqa: E712
    D["svc_any"] = (D["any_valid"] == True).astype(float)  # noqa: E712
    D["viol"] = (D["has_cf"] & (D["primary_valid"] == False)).astype(float)  # noqa: E712
    D["off_d"] = (D.get("OFF_dep") == True).astype(float)  # noqa: E712
    D["svc_obs"] = (D.get("primary_valid_obs") == True).astype(float)  # noqa: E712
    D["inc"] = D["incumbent_l1"].notna().astype(float)
    D["sem_inc"] = D["sem_incumbent_l1"].notna().astype(float)
    return D, diag, regen


def band(lo: float, hi: float, est: float, delta: float) -> str:
    if lo >= -delta and hi <= delta:
        return "equivalent"
    if lo > 0 and abs(est) >= delta:
        return "better"
    if hi < 0 and abs(est) >= delta:
        return "worse"
    return "inconclusive"


def paired(D: pd.DataFrame, a: str, b: str, B_cap: int, metrics, levels, Bboot, delta, sim, cell=True):
    """Paired differences a - b on identical query IDs (seed, SEQN) per cell."""
    out = []
    groups = D.groupby(["clf", "encoding"]) if cell else [(("all", "all"), D)]
    for (clf, enc), g in groups:
        sub = g[(g.B == B_cap) & (g.generator.isin([a, b]))]
        W = sub.pivot_table(index=["clf", "encoding", "seed", "SEQN"], columns="generator",
                            values=sorted({m[0] for m in metrics} | {m[1] for m in metrics}), aggfunc="first")
        W.columns = [f"{v}__{gg}" for v, gg in W.columns]
        W = W.reset_index()
        need = [f"{x}__{gg}" for m in metrics for x in m[:2] for gg in (a, b)]
        if any(c not in W for c in need):
            continue
        W = W.dropna(subset=need)
        if not len(W):
            continue
        for num, den, name in metrics:
            c = stats.ratio_diff_ci(W, f"{num}__{a}", f"{den}__{a}", f"{num}__{b}", f"{den}__{b}", levels=levels, B=Bboot)
            rec = {"contrast": f"{a} - {b}", "metric": name, "B": B_cap, "clf": clf, "encoding": enc,
                   "n_queries": len(W), "est": c["est"], "lo95": c["lo_0.9500"], "hi95": c["hi_0.9500"]}
            if sim in levels:
                rec["lo_sim"], rec["hi_sim"] = c[f"lo_{sim:.4f}"], c[f"hi_{sim:.4f}"]
                rec["band_sim"] = band(rec["lo_sim"], rec["hi_sim"], rec["est"], delta)
            rec["band95"] = band(rec["lo95"], rec["hi95"], rec["est"], delta)
            out.append(rec)
    return out


def cosuccess(D: pd.DataFrame, a: str, b: str, Bboot: int):
    """Proximity, sparsity, kNN, evaluations: paired on queries where both have a primary CF (+ coverage)."""
    out = []
    for (clf, enc), g in list(D[D.B == 1600].groupby(["clf", "encoding"])) + [(("all", "all"), D[D.B == 1600])]:
        sub = g[g.generator.isin([a, b])].copy()
        vals = [v for v in ("has", "primary_l1", "primary_groups", "used", "knn", "knn_flag") if v in sub]
        for v in ("knn", "knn_flag"):
            if v in sub:
                sub[v] = sub[v].astype(float)
        if sub.empty:
            continue
        W = sub.pivot_table(index=["clf", "encoding", "seed", "SEQN"], columns="generator", values=vals,
                            aggfunc="first", dropna=False)
        W.columns = [f"{v}__{gg}" for v, gg in W.columns]
        W = W.reset_index()
        if f"has__{a}" not in W or f"has__{b}" not in W:
            continue
        both = W[(W[f"has__{a}"] == 1) & (W[f"has__{b}"] == 1)].copy()
        # pivot(dropna=False) expands the full index product, so count queries from the long table
        rec = {"contrast": f"{a} - {b}", "clf": clf, "encoding": enc, "n_queries": int((sub.generator == a).sum()),
               "n_cosuccess": len(both)}
        for m in ("primary_l1", "primary_groups", "used", "knn", "knn_flag"):
            ca, cb = f"{m}__{a}", f"{m}__{b}"
            if ca not in both or cb not in both or both[[ca, cb]].isna().all().any():
                continue
            both["diff"] = both[ca].astype(float) - both[cb].astype(float)
            both["one"] = 1.0
            r = stats.ratio_ci(both.dropna(subset=["diff"]), "diff", "one", B=Bboot)
            rec[f"{m}_mean_{a}"] = both[ca].astype(float).mean()
            rec[f"{m}_mean_{b}"] = both[cb].astype(float).mean()
            rec[f"{m}_median_{a}"] = both[ca].astype(float).median()
            rec[f"{m}_median_{b}"] = both[cb].astype(float).median()
            rec[f"{m}_meandiff"], rec[f"{m}_lo95"], rec[f"{m}_hi95"] = r["est"], r["lo_0.9500"], r["hi_0.9500"]
        out.append(rec)
    return out


def cell_table(D: pd.DataFrame, Bboot: int, levels, sim):
    rows = []
    for (gen, B, clf, enc), g in D.groupby(["generator", "B", "clf", "encoding"]):
        row = {"generator": gen, "B": B, "clf": clf, "encoding": enc, "n_queries": len(g),
               "n_participants": g["SEQN"].nunique(), "n_with_cf": int(g["has"].sum()),
               "runtime_errors": int((g["status"] == "error").sum()), "stalled": int((g["status"] == "stalled_after_cap").sum()),
               "used_mean": g["used"].mean(), "exhausted_rate": g["exhausted"].mean(),
               "unverified_total": int(g["unverified"].sum()), "rejected_mean": g["rejected"].mean()}
        for num, den, name in (("has", "one", "coverage"), ("svc", "one", "svc_primary"), ("svc_any", "one", "svc_any"),
                               ("viol", "has", "violation"), ("off_d", "has", "sdr_off"), ("svc_obs", "one", "svc_primary_k3obs"),
                               ("inc", "one", "incumbent_found"), ("sem_inc", "one", "sem_incumbent_found")):
            c = stats.ratio_ci(g, num, den, levels=levels, B=Bboot)
            row[f"{name}"], row[f"{name}_lo95"], row[f"{name}_hi95"] = c["est"], c["lo_0.9500"], c["hi_0.9500"]
            if sim in levels:
                row[f"{name}_lo_sim"], row[f"{name}_hi_sim"] = c[f"lo_{sim:.4f}"], c[f"hi_{sim:.4f}"]
        row["primary_l1_median"] = g.loc[g.has == 1, "primary_l1"].median()
        row["incumbent_l1_median"] = g["incumbent_l1"].median()
        row["sem_incumbent_l1_median"] = g["sem_incumbent_l1"].median()
        rows.append(row)
    return pd.DataFrame(rows)


def diagnostics(diag: list[dict], children) -> pd.DataFrame:
    rows = []
    df = pd.DataFrame(diag)
    if df.empty:
        return pd.DataFrame()
    for gen, g in df.groupby("generator"):
        n = g["n_cand"].sum()
        row = {"generator": gen, "n_candidates_evaluated": int(n), "unique_share": g["n_unique"].sum() / n,
               "groups_changed_per_candidate": g["groups_changed_sum"].sum() / n}
        for gg in PAQ_GROUPS:
            row[f"parent1_share_{gg}"] = g[f"parent1_{gg}"].sum() / n
        for c in children:
            v = np.concatenate([x for x in g[f"vals_{c}"] if len(x)]) if g[f"vals_{c}"].map(len).sum() else np.array([])
            row[f"{c}_median"] = float(np.median(v)) if len(v) else np.nan
            row[f"{c}_iqr"] = (f"{np.quantile(v, .25):.0f}-{np.quantile(v, .75):.0f}" if len(v) else "")
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="outputs/g2/J")
    ap.add_argument("--out", default="reports/g5")
    ap.add_argument("--big-out", default="outputs/g5/J")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--processed", default="data/processed")
    ap.add_argument("--boot", type=int, default=None)
    ap.add_argument("--sens", action="append", default=[], help="name=run_dir (sensitivity cohorts)")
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

    def data_of(r: Path) -> str:
        man = json.loads((r / "manifest.json").read_text())
        return man["data"] if Path(man["data"]).exists() else str(Path(a.processed) / Path(man["data"]).name)

    D, diag, regen = run_models(run, data_of(run), cfg, MAIN_SOURCES, True, a.workers)
    D.to_csv(big / "per_query.csv.gz", index=False)
    summary = {"bootstrap_reps": Bboot, "simultaneous_level": sim, "delta": delta}

    # engineering: completeness + regen identity
    qs = pd.read_csv(run / "queries.csv")
    exp_n = len(qs) * 3
    comp = D.groupby(["generator", "B"]).size().rename("n").reset_index()
    comp["expected"] = exp_n
    comp["complete"] = comp["n"] == exp_n
    comp.to_csv(out / "completeness.csv", index=False)
    summary["all_cells_complete"] = bool(comp["complete"].all())
    summary["runtime_errors"] = int((D["status"] == "error").sum())
    summary["stalled"] = int((D["status"] == "stalled_after_cap").sum())
    if len(regen):
        rg = regen.groupby("generator")["identical"].agg(["sum", "size"]).reset_index()
        rg.to_csv(out / "regen_vs_g2.csv", index=False)
        summary["regen_identical"] = {r.generator: f"{int(r['sum'])}/{int(r['size'])}" for _, r in rg.iterrows()}
        summary["regen_all_identical"] = bool(regen["identical"].all())

    cells = cell_table(D, Bboot, levels, sim)
    cells.to_csv(out / "cells.csv", index=False)

    # E2 (primary RQ2): sk_dice - dice_random_m at B = 1600, simultaneous CI + delta band
    mets = [("svc", "one", "svc_primary"), ("svc_any", "one", "svc_any"), ("has", "one", "coverage")]
    e2 = pd.DataFrame(paired(D[D.src != "full"], "sk_dice", "dice_random_m", 1600, mets, levels, Bboot, delta, sim))
    e2.to_csv(out / "E2.csv", index=False)
    # secondary
    sec = []
    sec += paired(D[D.src != "full"], "sk_dice", "dice_filter", 1600, mets, (0.95,), Bboot, delta, sim)
    for abl in ("sk_dice_k1", "sk_dice_k12"):
        sec += paired(D[D.src != "full"], "sk_dice", abl, 1600, mets + [("viol", "has", "violation")], (0.95,), Bboot, delta, sim)
    Dp = D[(D.B == 1600) & (((D.generator == "dice_random") & (D.src == "full")) |
                           ((D.generator == "dice_random_m") & (D.src == "g5_B1600")))]
    sec += paired(Dp, "dice_random", "dice_random_m", 1600, [("viol", "has", "violation"), ("off_d", "has", "sdr_off"),
                                                            ("svc", "one", "svc_primary")], (0.95,), Bboot, delta, sim)
    for Bc in (100, 400, 1600):
        sec += paired(D[D.src != "full"], "sk_dice", "dice_filter", Bc, [("svc", "one", "svc_primary"), ("has", "one", "coverage")],
                      (0.95,), Bboot, delta, sim, cell=False)
        sec += paired(D[D.src != "full"], "sk_dice", "dice_random_m", Bc, [("svc", "one", "svc_primary")],
                      (0.95,), Bboot, delta, sim, cell=False)
    pd.DataFrame(sec).to_csv(out / "secondary_contrasts.csv", index=False)

    cs = cosuccess(D[D.src != "full"], "sk_dice", "dice_random_m", Bboot) + cosuccess(D[D.src != "full"], "sk_dice", "dice_filter", Bboot)
    pd.DataFrame(cs).to_csv(out / "cosuccess_proximity_knn_evals.csv", index=False)

    # budget curves (generator output + ledger incumbents)
    bc = cells[cells.generator.isin(["dice_random_m", "dice_filter", "sk_dice"]) & (cells.B.isin([100, 400, 1600]))]
    pooled = []
    for (gen, B), g in D[(D.src != "full") & D.generator.isin(["dice_random_m", "dice_filter", "sk_dice"])].groupby(["generator", "B"]):
        rec = {"generator": gen, "B": B, "n": len(g)}
        for num, den, name in (("has", "one", "coverage"), ("svc", "one", "svc_primary"), ("inc", "one", "incumbent_found"),
                               ("sem_inc", "one", "sem_incumbent_found")):
            c = stats.ratio_ci(g, num, den, B=Bboot)
            rec[name], rec[f"{name}_lo95"], rec[f"{name}_hi95"] = c["est"], c["lo_0.9500"], c["hi_0.9500"]
        rec["used_mean"] = g["used"].mean()
        rec["sem_incumbent_l1_median"] = g["sem_incumbent_l1"].median()
        pooled.append(rec)
    pd.DataFrame(pooled).to_csv(out / "budget_curves_pooled.csv", index=False)
    bc.to_csv(out / "budget_curves_by_cell.csv", index=False)

    # diagnostics
    b0 = joblib.load(next((run / "models").glob("*.joblib")))
    diagnostics(diag, b0["children"]).to_csv(out / "distribution_diagnostics.csv", index=False)

    # G5 HOLD rule: sk_dice coverage < 0.80 in >= 3/6 cells
    skc = cells[(cells.generator == "sk_dice") & (cells.B == 1600)]
    floor = cfg["gates"]["g5_sk_dice_coverage_floor"]
    n_fail = int((skc["coverage"] < floor["coverage_min"]).sum())
    summary["sk_dice_cells_coverage_below_0.80"] = n_fail
    summary["G5_hold"] = n_fail > floor["cells_failing_max"]
    summary["E2_bands_sim"] = {f"{r.clf}_{r.encoding}": f"{r.est:.3f} [{r.lo_sim:.3f}, {r.hi_sim:.3f}] {r.band_sim}"
                               for r in (e2[e2.metric == "svc_primary"].itertuples() if len(e2) else [])}

    # sensitivity: patched genetic (E1 analogue) and K3_obs (E2 under observed-range K3)
    pg = cells[cells.generator.isin(["dice_genetic", "dice_genetic_patched"]) & (cells.B == 1600)][
        ["generator", "clf", "encoding", "n_with_cf", "coverage", "svc_primary", "sdr_off", "sdr_off_lo_sim", "sdr_off_hi_sim"]]
    pg.to_csv(out / "sens_genetic_patched.csv", index=False)
    e2obs = pd.DataFrame(paired(D[D.src != "full"], "sk_dice", "dice_random_m", 1600, [("svc_obs", "one", "svc_primary_k3obs")],
                                levels, Bboot, delta, sim))
    e2obs.to_csv(out / "sens_k3obs_E2.csv", index=False)

    # sensitivity cohorts: E1 (dice_random SDR_OFF) and E2
    sens_rows = []
    for spec in a.sens:
        name, path = spec.split("=", 1)
        Ds, _, _ = run_models(Path(path), data_of(Path(path)), cfg, SENS_SOURCES, False, a.workers)
        Ds.to_csv(big / f"per_query_sens_{name}.csv.gz", index=False)
        cs_ = cell_table(Ds, Bboot, levels, sim)
        cs_.to_csv(out / f"sens_{name}_cells.csv", index=False)
        e1 = cs_[(cs_.generator == "dice_random")]
        strong = int((e1["sdr_off_lo_sim"] >= rho).sum())
        e2s = pd.DataFrame(paired(Ds, "sk_dice", "dice_random_m", 1600, mets[:1], levels, Bboot, delta, sim))
        e2s.to_csv(out / f"sens_{name}_E2.csv", index=False)
        if not len(e2s):
            e2s = pd.DataFrame({"band_sim": [], "est": [np.nan]}).iloc[:0]
        sens_rows.append({"sensitivity": name, "n_queries": int(len(Ds[Ds.generator == "dice_random"])),
                          "E1_strong_cells": strong,
                          "E1_sdr_off_range": f"{e1['sdr_off'].min():.3f}-{e1['sdr_off'].max():.3f}",
                          "E1_lo_sim_min": float(e1["sdr_off_lo_sim"].min()),
                          "E2_bands": ",".join(e2s["band_sim"]),
                          "E2_est_range": f"{e2s['est'].min():.3f}-{e2s['est'].max():.3f}"})
    if sens_rows:
        pd.DataFrame(sens_rows).to_csv(out / "sens_cohorts_summary.csv", index=False)
        summary["sensitivity_cohorts"] = sens_rows

    (out / "g5_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    pd.set_option("display.width", 250)
    print(json.dumps(summary, indent=2, default=str))
    print(e2.round(3).to_string())


if __name__ == "__main__":
    main()
