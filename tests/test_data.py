import numpy as np
import pandas as pd

from sk_dice.data import build_cohort
from sk_dice.rules import is_valid
from sk_dice.schema import NA, PAQ_GROUPS, canonical_features

N = np.nan


def make_raw(rows):
    """rows: list of dicts with any raw NHANES fields; fills sensible defaults."""
    out = []
    for i, r in enumerate(rows):
        d = {"SEQN": i + 1, "RIDAGEYR": 40, "RIAGENDR": 1, "RIDEXPRG": N,
             "BPXSY1": 120, "BPXSY2": 122, "BPXSY3": N, "BPXSY4": N,
             "BPXDI1": 70, "BPXDI2": 72, "BPXDI3": N, "BPXDI4": N, "BMXBMI": 25.0, "PAD680": 300,
             "SMQ020": 2, "SMQ040": N, "SMD641": N, "SMD650": N}
        for p, dd, m in PAQ_GROUPS.values():
            d.update({p: 2, dd: N, m: N})
        d.update(r)
        out.append(d)
    df = pd.DataFrame(out)
    cols = {"DEMO": ["SEQN", "RIDAGEYR", "RIAGENDR", "RIDEXPRG"],
            "BPX": ["SEQN"] + [f"BPXSY{i}" for i in range(1, 5)] + [f"BPXDI{i}" for i in range(1, 5)],
            "BMX": ["SEQN", "BMXBMI"],
            "PAQ": ["SEQN"] + [v for g in PAQ_GROUPS.values() for v in g] + ["PAD680"],
            "SMQ": ["SEQN", "SMQ020", "SMQ040", "SMD641", "SMD650"]}
    return {k: df[v].copy() for k, v in cols.items()}


def test_exclusions_and_canonical():
    raw = make_raw([
        {},                                                      # 1 keep: never smoker, inactive
        {"RIDAGEYR": 16},                                        # 2 age
        {"BPXSY1": N, "BPXSY2": N},                              # 3 no SBP
        {"BPXDI1": 0, "BPXDI2": 0},                              # 4 DBP all zero -> no valid DBP
        {"BMXBMI": N},                                           # 5 BMI
        {"PAD680": 9999},                                        # 6 PAD680 DK
        {"PAQ605": 9},                                           # 7 parent DK
        {"PAQ605": 1, "PAQ610": 3, "PAD615": 9999},              # 8 minutes DK
        {"PAQ605": 1, "PAQ610": 3, "PAD615": 60},                # 9 keep: active
        {"PAQ605": 2, "PAD615": 30},                             # 10 off but child present
        {"SMQ020": 1, "SMQ040": 3},                              # 11 keep: former
        {"SMQ020": 1, "SMQ040": 1, "SMD641": 30, "SMD650": 20},  # 12 keep: current
        {"SMQ020": 1, "SMQ040": 2, "SMD641": 0, "SMD650": N},    # 13 S2
        {"SMQ020": 1, "SMQ040": 1, "SMD641": 30, "SMD650": 999}, # 14 SMD650 DK
        {"SMQ020": 9},                                           # 15 SMQ020 DK
        {"BPXSY1": 150, "BPXSY2": 146},                          # 16 keep, y=1
        {"BPXDI1": 0, "BPXDI2": 95},                             # 17 keep, DBP0 ignored -> 95 -> y=1
    ])
    c = build_cohort(raw, use_smoking=True)
    df = c.data
    assert sorted(df["SEQN"]) == [1, 9, 11, 12, 16, 17]
    log = {r["step"]: r["excluded"] for r in c.log}
    assert log["age_lt_18"] == 1 and log["no_valid_sbp"] == 1 and log["no_valid_dbp"] == 1
    assert log["S2_current_smoker_smd641_zero_no_smd650"] == 1
    assert log["VIG_WORK.off_but_child_present"] == 1
    assert c.extras["dbp_zero_readings"] == 3
    r = df.set_index("SEQN")
    assert r.loc[9, "PAQ605"] == 1 and r.loc[9, "PAD615"] == 60
    assert r.loc[1, "PAQ605"] == 0 and r.loc[1, "PAD615"] == NA
    assert r.loc[1, "SMK_STATUS"] == 0 and r.loc[11, "SMK_STATUS"] == 1 and r.loc[12, "SMK_STATUS"] == 2
    assert r.loc[11, "SMD650"] == NA and r.loc[12, "SMD650"] == 20
    assert r.loc[16, "y"] == 1 and r.loc[17, "y"] == 1 and r.loc[1, "y"] == 0
    assert is_valid(df[canonical_features(True)]).all()


def test_paq_only_ignores_smq():
    raw = make_raw([{"SMQ020": 9}, {}])
    assert len(build_cohort(raw, use_smoking=False).data) == 2
    assert len(build_cohort(raw, use_smoking=True).data) == 1


def test_pregnancy_sensitivity():
    raw = make_raw([{"RIDEXPRG": 1, "RIAGENDR": 2}, {}])
    assert len(build_cohort(raw).data) == 2
    assert len(build_cohort(raw, exclude_pregnant=True).data) == 1


def test_xport_zero_artefact_fixed():
    from sk_dice.data import fix_xport_zeros
    df = pd.DataFrame({"SEQN": [1.0, 2.0], "BPXDI1": [5.397605346934028e-79, 70.0], "PAD680": [5.4e-79, 300.0]})
    out = fix_xport_zeros(df.copy())
    assert out.loc[0, "BPXDI1"] == 0.0 and out.loc[0, "PAD680"] == 0.0 and out.loc[1, "BPXDI1"] == 70.0
    raw = make_raw([{"BPXDI1": 5.397605346934028e-79, "BPXDI2": 5.397605346934028e-79}])
    raw = {k: fix_xport_zeros(v) for k, v in raw.items()}
    c = build_cohort(raw)
    assert len(c.data) == 0 and c.extras["dbp_zero_readings"] == 2
