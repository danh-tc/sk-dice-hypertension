"""Protocol consistency check (v1.0): YAML parse + completeness, registry vs recursive activation.

Usage: python scripts/check_protocol.py [--out protocol/validation_v1.0.txt]
Exit code 0 iff every check passes.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
NA = 0  # canonical sentinel for structural N/A

REQUIRED = {
    "protocol_version": None,
    "cycles": ["dev", "replication", "pool_cycles"],
    "label": ["rule", "dbp_zero_as_missing", "medication_aware", "survey_weights"],
    "cohort": ["min_age", "exclude_pregnant", "exclusion_order"],
    "features": ["immutable", "free", "groups", "derived", "activation", "structural_na_storage", "forbidden_prefixes"],
    "knowledge": ["registry", "k3_domain", "domains"],
    "encodings": ["zero", "median", "nan"],
    "na_rules": ["child", "off_mask", "on_literal"],
    "split": ["test_size", "stratify"],
    "seeds": None, "threshold": None,
    "classifiers": ["rf", "xgb", "tuning"],
    "queries": ["definition", "cap_per_cycle_classifier_seed", "frozen_before_generation", "desired_class"],
    "generation": ["search_space", "total_cfs", "rng_seed", "primary_cf", "budget", "matched_search", "generators"],
    "metrics": ["primary", "rq2_endpoint", "shortcut_types", "knn"],
    "statistics": ["ci", "simultaneous_ci", "primary_estimands", "practical_relevance_rho", "interpretation_band_delta"],
    "gates": ["g3_strong", "g3_narrowed", "g2_auroc_floor", "g2a_geco"],
}
REQUIRED_GENERATORS = ["dice_random", "dice_genetic", "dice_genetic_patched", "dice_random_m", "dice_filter",
                       "sk_dice", "sk_dice_k1", "sk_dice_k12", "geco", "post_filter"]

PAQ = {"VIG_WORK": ("PAQ605", "PAQ610", "PAD615"), "MOD_WORK": ("PAQ620", "PAQ625", "PAD630"),
       "TRANSPORT": ("PAQ635", "PAQ640", "PAD645"), "VIG_REC": ("PAQ650", "PAQ655", "PAD660"),
       "MOD_REC": ("PAQ665", "PAQ670", "PAD675")}


def parse_domain(s: str):
    s = s.strip()
    if s.startswith("int["):
        lo, hi = s[4:-1].split(",")
        return lambda v: float(v).is_integer() and int(lo) <= v <= int(hi)
    if s.startswith("{"):
        vals = {int(t) for t in s[1:-1].split(",")}
        return lambda v: v in vals
    raise ValueError(s)


# ---- formal (protocol §3.1-3.2) definition, written independently of the registry ----
def formal_activation(state: dict) -> dict:
    a = {}
    for g, (p, d, m) in PAQ.items():
        a[d] = a[m] = state[p] == 1
    a["SMK_STATUS"] = state["SMQ020"] == 1
    a["SMD650"] = (state["SMK_STATUS"] == 2) and a["SMK_STATUS"]  # recursive over ancestors
    return a


FORMAL_DOMAIN = {"SMK_STATUS": {1, 2}}


def formal_in_domain(child, v):
    if child == "SMK_STATUS":
        return v in {1, 2}
    if child == "SMD650":
        return float(v).is_integer() and 1 <= v <= 95
    if child.startswith("PAQ"):
        return float(v).is_integer() and 1 <= v <= 7
    return float(v).is_integer() and 10 <= v <= 1439  # PAD minutes


def formal_violations(state):
    a = formal_activation(state)
    out = set()
    for c, act in a.items():
        v = state[c]
        if not act and v != NA:
            out.add(("K1", c))
        if act and v == NA:
            out.add(("K2", c))
        if act and v != NA and not formal_in_domain(c, v):
            out.add(("K3", c))
    return out


def registry_violations(rules, state):
    out = set()
    for r in rules:
        if r["rule_type"] == "domain":
            continue
        act = eval(r["activation_expr"], {}, dict(state))  # noqa: S307 (trusted repo file)
        v = state[r["child"]]
        kind = r["rule_type"][:2]
        if kind == "K1" and not act and v != NA:
            out.add(("K1", r["child"]))
        elif kind == "K2" and act and v == NA:
            out.add(("K2", r["child"]))
        elif kind == "K3" and act and v != NA and not parse_domain(r["domain"])(v):
            out.add(("K3", r["child"]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    lines, ok = [], True

    def check(cond, msg):
        nonlocal ok
        ok &= bool(cond)
        lines.append(("PASS " if cond else "FAIL ") + msg)

    cfg = yaml.safe_load((ROOT / "configs/protocol_v1.yaml").read_text())
    check(isinstance(cfg, dict), "YAML parses to a mapping")
    for sec, keys in REQUIRED.items():
        check(sec in cfg, f"section '{sec}' present")
        for k in keys or []:
            check(isinstance(cfg.get(sec), dict) and k in cfg[sec], f"key '{sec}.{k}' present")
    check(cfg["queries"]["frozen_before_generation"] is True, "queries.frozen_before_generation == true")
    check(cfg["queries"]["desired_class"] == 0, "queries.desired_class == 0")
    for g in REQUIRED_GENERATORS:
        check(g in cfg["generation"]["generators"], f"generator '{g}' defined")
    check(cfg["seeds"] == [42, 43, 44, 45, 46], "seeds 42-46")
    check(cfg["statistics"]["practical_relevance_rho"] == 0.10, "rho == 0.10")
    check(cfg["statistics"]["interpretation_band_delta"] == 0.05, "delta == 0.05")
    check(cfg["generation"]["budget"]["primary_cap"] == 1600, "primary budget cap 1600")
    check(cfg["generation"]["budget"]["ledger"]["raise_on_cap"] is False, "ledger never raises on cap")

    rules = list(csv.DictReader((ROOT / cfg["knowledge"]["registry"]).open()))
    ids = [r["rule_id"] for r in rules]
    check(len(ids) == len(set(ids)), f"rule IDs unique ({len(ids)} rules)")
    children = [c for g in PAQ.values() for c in g[1:]] + ["SMK_STATUS", "SMD650"]
    for c in children:
        types = {r["rule_type"] for r in rules if r["child"] == c}
        check({"K1_off", "K2_on", "K3_value"} <= types, f"child {c} has K1, K2, K3")
    groups = cfg["features"]["groups"]
    for g, (p, d, m) in PAQ.items():
        check(groups[g]["parent"] == p and groups[g]["children"] == [d, m], f"YAML group {g} matches registry layout")
    check(groups["SMOKING"]["children"] == ["SMK_STATUS", "SMD650"] and groups["SMOKING"]["root"] == "SMQ020",
          "YAML SMOKING group = SMQ020 -> SMK_STATUS -> SMD650")
    check(cfg["features"]["structural_na_storage"] == NA, "structural N/A sentinel = 0")

    # Exhaustive SMOKING enumeration: SMQ020 x SMK_STATUS{NA,1,2,3(out)} x SMD650{NA,10,200(out)}
    base = {p: 0 for g in PAQ.values() for p in g}
    n_smk = 0
    for s020, st, cig in itertools.product([0, 1], [NA, 1, 2, 3], [NA, 10, 200]):
        state = dict(base, SMQ020=s020, SMK_STATUS=st, SMD650=cig)
        f, r = formal_violations(state), registry_violations(rules, state)
        n_smk += 1
        check(f == r, f"SMOKING state SMQ020={s020} SMK_STATUS={st} SMD650={cig}: formal={sorted(f)} registry={sorted(r)}")
    # Key case from final review: ancestor NA => descendant inactive
    st = dict(base, SMQ020=1, SMK_STATUS=NA, SMD650=10)
    check(registry_violations(rules, st) == {("K2", "SMK_STATUS"), ("K1", "SMD650")},
          "SMQ020=1, SMK_STATUS=NA, SMD650=10 -> K2_STATUS + K1_SMD650 (inactive descendant)")
    # Exhaustive PAQ per group: parent{0,1} x days{NA,3,9} x minutes{NA,30,5,2000}
    n_paq = 0
    for g, (p, d, m) in PAQ.items():
        for pv, dv, mv in itertools.product([0, 1], [NA, 3, 9], [NA, 30, 5, 2000]):
            state = dict(base, SMQ020=0, SMK_STATUS=NA, SMD650=NA, **{p: pv, d: dv, m: mv})
            n_paq += 1
            ok_state = formal_violations(state) == registry_violations(rules, state)
            if not ok_state:
                check(False, f"PAQ {g} state {pv},{dv},{mv}")
    check(True, f"PAQ enumeration: {n_paq} states compared, formal == registry")
    lines.append(f"INFO SMOKING states compared: {n_smk}")

    report = "\n".join(lines) + f"\n\nOVERALL: {'PASS' if ok else 'FAIL'}\n"
    print(report)
    if args.out:
        Path(args.out).write_text(report)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
