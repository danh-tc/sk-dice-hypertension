"""G3: semantic shortcut identification on cycle J (protocol v1.0 §3.4, §7, §8, 03 §G3).

python scripts/g3_analyze.py --run outputs/g2/J --out reports/g3 --workers 12
Inputs: G2 models + full-run records (incl. candidate logs of dice_random / dice_genetic). No retraining.
All re-predictions here are evaluation-time (not search budget); counts reported in evaltime_predictions.csv.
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
from sk_dice.rules import classify, violations  # noqa: E402
from sk_dice.schema import PAQ_GROUPS  # noqa: E402
from sk_dice.space import Space  # noqa: E402

STANDARD = ("dice_random", "dice_genetic")
GENS = ("dice_random", "dice_genetic", "dice_random_m", "dice_filter")
ENCS = ("zero", "median", "nan")
CHILD_GROUP = {c: g for g, (p, d, m) in PAQ_GROUPS.items() for c in (d, m)}
CHILD_GROUP.update({"SMK_STATUS": "SMOKING", "SMD650": "SMOKING"})


def load_model_records(run: Path, gen: str, clf: str, enc: str, seed: int) -> list[dict]:
    recs = []
    for p in sorted((run / "full" / gen).glob(f"{clf}_{enc}_{seed}_c*.pkl.gz")):
        with gzip.open(p, "rb") as fh:
            recs += pickle.load(fh)["records"]
    return recs


def per_model(run: str, data_path: str, clf: str, enc: str, seed: int) -> dict:
    run = Path(run)
    b = joblib.load(run / "models" / f"{clf}_{enc}_{seed}.joblib")
    f = b["fitted"]
    set_single_thread(f.model)
    F = b["features"]
    df = pd.read_csv(data_path)
    train, test = df.loc[b["train_index"]], df.loc[b["test_index"]]
    sp = Space(b["use_smoking"], train)
    ev = {"p1": 0, "dependence": 0, "logs_off": 0}

    # ---- P1 on all factual rows ----
    p1 = shortcut.check_P1(f, df[F])
    ev["p1"] = 3 * len(df)

    # ---- per-query rows for all generators ----
    rows, prim_rows, tax = [], [], []
    mech = []
    for gen in GENS:
        recs = load_model_records(run, gen, clf, enc, seed)
        for r in recs:
            rows.append({"generator": gen, "clf": clf, "encoding": enc, "seed": seed, "SEQN": r["SEQN"],
                         "status": r["status"], "has_cf": bool(r["has_cf"]),
                         "primary_valid": r["primary_valid"], "any_valid": r["any_valid"],
                         "primary_l1": r["primary_l1"], "primary_groups": r["primary_groups"],
                         "sem_incumbent_l1": r["sem_incumbent_l1"], "used": r["used"]})
            if r["has_cf"]:
                prim_rows.append((gen, r["SEQN"], r["primary"]))
            if gen == "dice_random" and r.get("log_X") is not None and len(r["log_p"]):
                X = pd.DataFrame(np.round(r["log_X"].astype(float), 4), columns=F)
                lab = classify(X).to_numpy()
                off_only = lab == "OFF-only"
                pchild = r["log_p"].astype(float)
                n_off, n_off_flip, n_induced = int(off_only.sum()), 0, 0
                if n_off:
                    Xo = X[off_only]
                    p_off = f.proba(Xo, "off_mask")
                    ev["logs_off"] += len(Xo)
                    flip = pchild[off_only] < 0.5
                    n_off_flip = int(flip.sum())
                    n_induced = int((flip & (p_off >= 0.5)).sum())
                mech.append({"clf": clf, "encoding": enc, "seed": seed, "SEQN": r["SEQN"], "n_cand": len(lab),
                             "n_off_only": n_off, "n_off_only_flip": n_off_flip, "n_induced": n_induced})
    Q = pd.DataFrame(rows)

    # ---- dependence labels on primary CFs ----
    dep = pd.DataFrame()
    if prim_rows:
        P = pd.DataFrame([x for _, _, x in prim_rows], columns=F)
        d = shortcut.dependence(f, P)
        ev["dependence"] = 4 * len(P)
        d["generator"] = [g for g, _, _ in prim_rows]
        d["SEQN"] = [s for _, s, _ in prim_rows]
        d["vtype"] = classify(P).to_numpy()
        vv = violations(P)
        vv["generator"] = d["generator"].to_numpy()
        t = vv.groupby("generator").sum().reset_index().melt(id_vars="generator", var_name="rule", value_name="n")
        t["child"] = t["rule"].str.split("|").str[0]
        t["K"] = t["rule"].str.split("|").str[1]
        t["group"] = t["child"].map(CHILD_GROUP)
        t["clf"], t["encoding"], t["seed"] = clf, enc, seed
        tax.append(t)
        # shortcut cost inputs: values of switched-on children in OFF-inc primary CFs
        d["off_vals"] = [shortcut.off_values_by_unit(P.iloc[[i]]) for i in range(len(P))]
        dep = d
        dep["clf"], dep["encoding"], dep["seed"] = clf, enc, seed
        # ---- kNN on primary CFs of standard generators + factual test rows ----
        Etr = f.encoder.transform(train[F]).to_numpy(float)
        rngE = knn.encoded_ranges(Etr)
        Ete = f.encoder.transform(test[F]).to_numpy(float)
        Ecf = f.encoder.transform(P, "child").to_numpy(float)
        res = {}
        for name, fam, pen in (("gower", "gower", 1.0), ("gower_pen05", "gower", 0.5), ("euclid", "euclid", 1.0)):
            ks = (5, 1, 10) if name == "gower" else (5,)
            dt = knn.d_knn(Ete, Etr, rngE, ks=ks, family=fam, penalty=pen)
            dc = knn.d_knn(Ecf, Etr, rngE, ks=ks, family=fam, penalty=pen)
            for k in ks:
                tag = name if k == 5 else f"{name}_k{k}"
                res[tag] = (dc[k], float(np.quantile(dt[k], 0.95)))
        # canonical group-aware (explanatory)
        Xtr, Xte, Xcf = (train[F].to_numpy(float), test[F].to_numpy(float), P.to_numpy(float))
        dt = np.concatenate([knn.knn_mean(knn.group_aware_canonical(Xte[s:s + 512], Xtr, sp), 5)
                             for s in range(0, len(Xte), 512)])
        dc = np.concatenate([knn.knn_mean(knn.group_aware_canonical(Xcf[s:s + 512], Xtr, sp), 5)
                             for s in range(0, len(Xcf), 512)])
        res["canonical_group"] = (dc, float(np.quantile(dt, 0.95)))
        for tag, (vals, tau) in res.items():
            dep[f"knn_{tag}"] = vals
            dep[f"tau_{tag}"] = tau
        dep = dep.reset_index(drop=True)
    return {"Q": Q, "dep": dep, "tax": pd.concat(tax) if tax else pd.DataFrame(), "mech": pd.DataFrame(mech),
            "p1": {"clf": clf, "encoding": enc, "seed": seed, "max_abs_diff": p1, "n_rows": len(df)},
            "ev": {"clf": clf, "encoding": enc, "seed": seed, **ev}}


# ----------------------------------------------------------------------------- aggregation
def lvl_cols(d: dict, prefix: str, sim: float) -> dict:
    return {f"{prefix}est": d["est"], f"{prefix}lo95": d["lo_0.9500"], f"{prefix}hi95": d["hi_0.9500"],
            f"{prefix}lo_sim": d[f"lo_{sim:.4f}"], f"{prefix}hi_sim": d[f"hi_{sim:.4f}"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="outputs/g2/J")
    ap.add_argument("--out", default="reports/g3")
    ap.add_argument("--big-out", default="outputs/g3/J")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--processed", default="data/processed")
    ap.add_argument("--boot", type=int, default=None)
    ap.add_argument("--config", default=str(ROOT / "configs/protocol_v1.yaml"))
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    run, out, big = Path(a.run), Path(a.out), Path(a.big_out)
    out.mkdir(parents=True, exist_ok=True)
    big.mkdir(parents=True, exist_ok=True)
    man = json.loads((run / "manifest.json").read_text())
    data_path = man["data"] if Path(man["data"]).exists() else str(Path(a.processed) / Path(man["data"]).name)
    rho = cfg["statistics"]["practical_relevance_rho"]
    B = a.boot or cfg["statistics"]["ci"]["reps"]
    cells_n = cfg["statistics"]["simultaneous_ci"]["cells"]
    sim = stats.bonferroni_level(cells_n)
    levels = (0.95, sim)
    min_on = cfg["gates"]["min_on_only_n_per_cell"]

    jobs = [(str(run), data_path, c, e, s) for s in cfg["seeds"] for c in ("rf", "xgb") for e in ENCS]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        res = list(ex.map(per_model, *zip(*jobs)))
    Q = pd.concat([r["Q"] for r in res], ignore_index=True)
    dep = pd.concat([r["dep"] for r in res if len(r["dep"])], ignore_index=True)
    tax = pd.concat([r["tax"] for r in res if len(r["tax"])], ignore_index=True)
    mech = pd.concat([r["mech"] for r in res if len(r["mech"])], ignore_index=True)
    p1 = pd.DataFrame([r["p1"] for r in res])
    evt = pd.DataFrame([r["ev"] for r in res])
    p1.to_csv(out / "p1_check.csv", index=False)
    evt.to_csv(out / "evaltime_predictions.csv", index=False)
    dep.drop(columns=["off_vals"]).to_csv(big / "primary_dependence.csv.gz", index=False)

    # join dependence onto per-query table
    key = ["generator", "clf", "encoding", "seed", "SEQN"]
    D = Q.merge(dep[key + ["OFF", "ON", "DOM", "OFF_dep", "ON_dep", "DOM_dep", "vtype"]], on=key, how="left")
    D["one"] = 1.0
    D["has"] = D["has_cf"].astype(float)
    D["svc"] = (D["primary_valid"] == True).astype(float)  # noqa: E712
    D["svc_any"] = (D["any_valid"] == True).astype(float)  # noqa: E712
    D["viol"] = ((D["has_cf"]) & (D["primary_valid"] == False)).astype(float)  # noqa: E712
    for t in ("OFF", "ON", "DOM"):
        D[f"{t}_inc"] = D[t].fillna(False).astype(float)
        D[f"{t}_d"] = D[f"{t}_dep"].astype(float).fillna(0.0)
    D.to_csv(big / "per_query.csv.gz", index=False)

    # ---------------- query / participant counts ----------------
    qs = pd.read_csv(run / "queries.csv")
    cnt = qs.groupby("clf").agg(n_queries=("SEQN", "size"), n_unique_participants=("SEQN", "nunique")).reset_index()
    cnt.to_csv(out / "query_participant_counts.csv", index=False)

    # ---------------- E1 + OFF/ON/DOM SDR per generator x cell ----------------
    sdr_rows, seed_rows = [], []
    for gen in GENS:
        for clf in ("rf", "xgb"):
            for enc in ENCS:
                g = D[(D.generator == gen) & (D.clf == clf) & (D.encoding == enc)]
                row = {"generator": gen, "clf": clf, "encoding": enc, "n_queries": len(g),
                       "n_participants": g["SEQN"].nunique(), "n_with_cf": int(g["has"].sum())}
                row.update(lvl_cols(stats.ratio_ci(g, "has", "one", levels=levels, B=B), "coverage_", sim))
                row.update(lvl_cols(stats.ratio_ci(g, "svc", "one", levels=levels, B=B), "svc_primary_", sim))
                row.update(lvl_cols(stats.ratio_ci(g, "svc_any", "one", levels=levels, B=B), "svc_any_", sim))
                row.update(lvl_cols(stats.ratio_ci(g, "viol", "has", levels=levels, B=B), "violation_", sim))
                for t in ("OFF", "ON", "DOM"):
                    if t == "ON" and enc == "zero":
                        row["SDR_ON_note"] = "not identifiable under zero"
                        continue
                    row[f"n_{t}_inc"] = int(g[f"{t}_inc"].sum())
                    row[f"n_{t}_dep"] = int(g[f"{t}_d"].sum())
                    row.update(lvl_cols(stats.ratio_ci(g, f"{t}_d", "has", levels=levels, B=B), f"SDR_{t}_", sim))
                    row.update(lvl_cols(stats.ratio_ci(g, f"{t}_d", "one", levels=levels, B=B), f"SDR_{t}_alleligible_", sim))
                    if g[f"{t}_inc"].sum() > 0:
                        c = stats.ratio_ci(g, f"{t}_d", f"{t}_inc", levels=(0.95,), B=B)
                        row[f"SDR_{t}_conditional_est"], row[f"SDR_{t}_conditional_lo95"], row[f"SDR_{t}_conditional_hi95"] = \
                            c["est"], c["lo_0.9500"], c["hi_0.9500"]
                    if t == "ON":
                        # 03 §G3: "n ON-only primary CF < 30 -> insufficient n" (ON-only, not every ON-inconsistent CF)
                        row["n_ON_only"] = int((g["vtype"] == "ON-only").sum())
                        row["SDR_ON_insufficient_n"] = bool(row["n_ON_only"] < min_on)
                sdr_rows.append(row)
                for s, gs in g.groupby("seed"):
                    den = gs["has"].sum()
                    seed_rows.append({"generator": gen, "clf": clf, "encoding": enc, "seed": s,
                                      "SDR_OFF": gs["OFF_d"].sum() / den if den else np.nan,
                                      "svc_primary": gs["svc"].mean(), "coverage": gs["has"].mean()})
    sdr = pd.DataFrame(sdr_rows)
    sdr.to_csv(out / "sdr_by_cell.csv", index=False)
    sd = pd.DataFrame(seed_rows)
    sd.to_csv(out / "sdr_by_seed.csv", index=False)
    seedsum = sd.groupby(["generator", "clf", "encoding"]).agg(
        SDR_OFF_mean=("SDR_OFF", "mean"), SDR_OFF_sd=("SDR_OFF", "std"),
        seeds_ge_rho=("SDR_OFF", lambda x: int((x >= rho).sum())), n_seeds=("SDR_OFF", "size")).reset_index()
    seedsum.to_csv(out / "sdr_seed_variability.csv", index=False)

    # ---------------- G3 decision (frozen; 03 §G3) ----------------
    e1 = sdr[sdr.generator.isin(STANDARD)][["generator", "clf", "encoding", "n_with_cf", "SDR_OFF_est",
                                             "SDR_OFF_lo_sim", "SDR_OFF_hi_sim", "SDR_OFF_lo95", "SDR_OFF_hi95"]]
    strong_cells = int(((e1.generator == "dice_random") & (e1.SDR_OFF_lo_sim >= rho)).sum())
    narrowed = {g: int(((e1.generator == g) & (e1.SDR_OFF_est >= rho) & (e1.SDR_OFF_lo_sim > 0.05)).sum())
                for g in STANDARD}
    if strong_cells == 6:
        decision = "GO - Strong"
    elif max(narrowed.values()) >= 4:
        decision = "GO - Narrowed"
    else:
        decision = "HOLD"
    e1.to_csv(out / "E1_sdr_off.csv", index=False)

    # ---------------- secondary contrasts (paired, 95% CI) ----------------
    con = []
    for gen in STANDARD:
        for clf in ("rf", "xgb"):
            W = D[(D.generator == gen) & (D.clf == clf)].pivot_table(
                index=["seed", "SEQN"], columns="encoding", values=["OFF_d", "has", "svc", "one"], aggfunc="first")
            W.columns = [f"{v}_{e}" for v, e in W.columns]
            W = W.reset_index()
            for e in ("median", "nan"):
                c = stats.ratio_diff_ci(W, f"OFF_d_{e}", f"has_{e}", "OFF_d_zero", "has_zero", B=B)
                con.append({"contrast": f"SDR_OFF {e} - zero", "generator": gen, "clf": clf, "est": c["est"],
                            "lo95": c["lo_0.9500"], "hi95": c["hi_0.9500"]})
                c = stats.ratio_diff_ci(W, f"svc_{e}", f"one_{e}", "svc_zero", "one_zero", B=B)
                con.append({"contrast": f"SVC-primary {e} - zero", "generator": gen, "clf": clf, "est": c["est"],
                            "lo95": c["lo_0.9500"], "hi95": c["hi_0.9500"]})
    for clf in ("rf", "xgb"):
        for enc in ENCS:
            W = D[(D.generator.isin(["dice_random", "dice_random_m"])) & (D.clf == clf) & (D.encoding == enc)].pivot_table(
                index=["seed", "SEQN"], columns="generator", values=["viol", "has", "svc", "one"], aggfunc="first")
            W.columns = [f"{v}_{g}" for v, g in W.columns]
            W = W.reset_index()
            c = stats.ratio_diff_ci(W, "viol_dice_random", "has_dice_random", "viol_dice_random_m", "has_dice_random_m", B=B)
            con.append({"contrast": "violation dice_random - dice_random_m (post-hoc)", "generator": "-", "clf": clf,
                        "encoding": enc, "est": c["est"], "lo95": c["lo_0.9500"], "hi95": c["hi_0.9500"]})
    pd.DataFrame(con).to_csv(out / "secondary_contrasts.csv", index=False)

    # post_filter (descriptive): dice_random output filtered by V afterwards
    pf = D[D.generator == "dice_random"].groupby(["clf", "encoding"]).agg(
        post_filter_coverage=("svc_any", "mean"), n=("svc_any", "size")).reset_index()
    pf.to_csv(out / "post_filter.csv", index=False)

    # ---------------- mechanism metrics (7.2) ----------------
    mrows = []
    for (clf, enc), g in mech.groupby(["clf", "encoding"]):
        g = g.groupby(["seed", "SEQN"]).sum(numeric_only=True).reset_index()
        a1 = stats.ratio_ci(g, "n_induced", "n_off_only", B=B)
        a2 = stats.ratio_ci(g, "n_induced", "n_off_only_flip", B=B)
        a3 = stats.ratio_ci(g, "n_off_only", "n_cand", B=B)
        mrows.append({"clf": clf, "encoding": enc, "n_candidates": int(g["n_cand"].sum()),
                      "share_off_only": a3["est"], "n_off_only": int(g["n_off_only"].sum()),
                      "induced_flip_rate": a1["est"], "induced_lo95": a1["lo_0.9500"], "induced_hi95": a1["hi_0.9500"],
                      "induced_among_flipped_off_only": a2["est"], "induced_among_lo95": a2["lo_0.9500"],
                      "induced_among_hi95": a2["hi_0.9500"]})
    pd.DataFrame(mrows).to_csv(out / "mechanism_candidate_flip.csv", index=False)

    cost = []
    dd = dep.merge(Q[key + ["primary_l1", "sem_incumbent_l1"]], on=key, how="left")
    for (gen, clf, enc), g in dd[dd.generator.isin(STANDARD)].groupby(["generator", "clf", "encoding"]):
        o = g[g["OFF_dep"] == True]  # noqa: E712
        units = {u: [v for dct in o["off_vals"] for v in dct.get(u, [])] for u in ("days", "minutes", "smd650", "smk_status")}
        has_sem = o["sem_incumbent_l1"].notna()
        closer = has_sem & (o["sem_incumbent_l1"] < o["primary_l1"] - 1e-9)
        o = o.assign(closer=closer.astype(float), has_sem=has_sem.astype(float), one=1.0)
        cc = stats.ratio_ci(o, "closer", "one", B=B) if len(o) else {"est": np.nan, "lo_0.9500": np.nan, "hi_0.9500": np.nan}
        rec = {"generator": gen, "clf": clf, "encoding": enc, "n_off_dep": len(o),
               "share_with_semantic_valid_in_log": float(has_sem.mean()) if len(o) else np.nan,
               "share_strictly_closer_semantic_valid": cc["est"], "closer_lo95": cc["lo_0.9500"], "closer_hi95": cc["hi_0.9500"],
               "median_primary_l1": o["primary_l1"].median(),
               "median_sem_incumbent_l1": o.loc[has_sem, "sem_incumbent_l1"].median(),
               "median_l1_gap_sem_minus_primary": (o.loc[has_sem, "sem_incumbent_l1"] - o.loc[has_sem, "primary_l1"]).median()}
        for u in ("days", "minutes", "smd650"):
            rec[f"n_switched_on_{u}"] = len(units[u])
            rec[f"median_switched_on_{u}"] = float(np.median(units[u])) if units[u] else np.nan
        rec["share_minutes_le_15"] = float(np.mean(np.array(units["minutes"]) <= 15)) if units["minutes"] else np.nan
        rec["n_switched_on_smk_status"] = len(units["smk_status"])
        rec["smk_status_values_former_current"] = (f"{sum(v == 1 for v in units['smk_status'])}/"
                                                   f"{sum(v == 2 for v in units['smk_status'])}")
        cost.append(rec)
    pd.DataFrame(cost).to_csv(out / "mechanism_shortcut_cost.csv", index=False)

    tx = tax.groupby(["generator", "group", "K"])["n"].sum().unstack("K", fill_value=0).reset_index()
    tx.to_csv(out / "rule_taxonomy.csv", index=False)
    vt = dep.groupby(["generator", "clf", "encoding", "vtype"]).size().unstack("vtype", fill_value=0).reset_index()
    vt.to_csv(out / "violation_types_by_cell.csv", index=False)

    # ---------------- kNN detection (7.3) ----------------
    kv = ["gower", "gower_pen05", "euclid", "gower_k1", "gower_k10", "canonical_group"]
    det, cell_lab = [], {}
    kd = dep[dep.generator.isin(STANDARD)].merge(Q[key + ["primary_valid", "primary_l1"]], on=key, how="left")
    cfgk = cfg["metrics"]["knn"]
    for (clf, enc), g in kd.groupby(["clf", "encoding"]):
        lab = g["OFF_dep"].astype(bool).to_numpy()
        for v in kv:
            score = g[f"knn_{v}"].to_numpy()
            flag = score > g[f"tau_{v}"].to_numpy()
            au = stats.auroc_ci(score, lab, g["SEQN"].to_numpy(), B=B)
            rec = float(flag[lab].mean()) if lab.any() else np.nan
            sv = (g["primary_valid"] == True).to_numpy()  # noqa: E712
            fpr = float(flag[sv].mean()) if sv.any() else np.nan
            terc = pd.qcut(g["primary_l1"].rank(method="first"), 3, labels=False)
            pa = [stats.auroc(score[terc == t], lab[terc == t]) for t in range(3)]
            dlab = ("detects" if (au["est"] >= cfgk["detects"]["auroc_min"] and au["lo_0.9500"] >= cfgk["detects"]["auroc_ci_low_min"]
                                  and rec >= cfgk["detects"]["recall_at_p95_min"])
                    else "does_not_detect" if (au["est"] < cfgk["does_not_detect"]["auroc_max"]
                                               or rec < cfgk["does_not_detect"]["or_recall_at_p95_max"])
                    else "partial")
            det.append({"clf": clf, "encoding": enc, "variant": v, "n_cf": len(g), "n_off_dep": int(lab.sum()),
                        "auroc": au["est"], "auroc_lo95": au["lo_0.9500"], "auroc_hi95": au["hi_0.9500"],
                        "recall_at_tau95": rec, "fpr_at_tau95_semvalid": fpr,
                        "auroc_l1_tertile1": pa[0], "auroc_l1_tertile2": pa[1], "auroc_l1_tertile3": pa[2],
                        "cell_label": dlab, "role": "primary" if v == "gower" else (
                            "explanatory" if v == "canonical_group" else "sensitivity")})
    det = pd.DataFrame(det)
    for (clf, enc), g in det.groupby(["clf", "encoding"]):
        labs = set(g[g.role != "explanatory"]["cell_label"])
        prim = g[g.variant == "gower"]["cell_label"].iloc[0]
        cell_lab[(clf, enc)] = "partial" if {"detects", "does_not_detect"} <= labs else prim
    det.to_csv(out / "knn_detection.csv", index=False)
    lab_counts = pd.Series(list(cell_lab.values())).value_counts().to_dict()
    need = cfgk["detects"]["cells_min"]
    knn_branch = ("kNN detects" if lab_counts.get("detects", 0) >= need else
                  "kNN does not detect" if lab_counts.get("does_not_detect", 0) >= cfgk["does_not_detect"]["cells_min"]
                  else "Partial")

    summary = {
        "P1_max_abs_diff": float(p1["max_abs_diff"].max()), "P1_pass_models": int((p1["max_abs_diff"] <= 1e-12).sum()),
        "n_models": len(p1), "all_primary_classified": bool(dep["vtype"].isin(
            ["consistent", "OFF-only", "ON-only", "DOM-only", "mixed"]).all()),
        "rho": rho, "simultaneous_level": sim, "bootstrap_reps": B, "bootstrap_seed": stats.RNG_SEED,
        "strong_cells_dice_random": strong_cells, "narrowed_cells": narrowed, "G3_decision": decision,
        "knn_cell_labels": {f"{k[0]}_{k[1]}": v for k, v in cell_lab.items()}, "knn_branch": knn_branch,
        "query_participant_counts": cnt.to_dict(orient="records"),
        "evaltime_predictions_total": int(evt[["p1", "dependence", "logs_off"]].sum().sum()),
    }
    (out / "g3_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    pd.set_option("display.width", 250)
    print(json.dumps(summary, indent=2, default=str))
    print(e1.round(3).to_string())


if __name__ == "__main__":
    main()
