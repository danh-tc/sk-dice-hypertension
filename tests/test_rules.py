import itertools
from pathlib import Path

import pandas as pd
import pytest

from sk_dice.rules import RegistryValidator, classify, is_valid, violations
from sk_dice.schema import NA, PAQ_GROUPS, canonical_features

ROOT = Path(__file__).resolve().parents[1]
REG = RegistryValidator(ROOT / "configs/rule_registry_v1.csv")


def base_row(**kw):
    r = {"RIDAGEYR": 50, "RIAGENDR": 1, "BMXBMI": 27.0, "PAD680": 300}
    for p, d, m in PAQ_GROUPS.values():
        r.update({p: 0, d: NA, m: NA})
    r.update({"SMQ020": 0, "SMK_STATUS": NA, "SMD650": NA})
    r.update(kw)
    return r


def viol_set(row):
    v = violations(pd.DataFrame([row]))
    return {(k.split("|")[1], k.split("|")[0]) for k, val in v.iloc[0].items() if val}


def reg_set(row):
    return {x for x in REG.row_violations(row) if x[0] != "DOMAIN"}


@pytest.mark.parametrize("row,expected", [
    (base_row(), set()),
    (base_row(PAQ605=1, PAQ610=3, PAD615=60), set()),
    (base_row(PAQ605=0, PAD615=10), {("K1", "PAD615")}),                       # OFF-inc: no activity but minutes
    (base_row(PAQ605=1, PAQ610=3, PAD615=NA), {("K2", "PAD615")}),               # ON-inc
    (base_row(PAQ605=1, PAQ610=8, PAD615=60), {("K3", "PAQ610")}),               # days > 7
    (base_row(PAQ605=1, PAQ610=2.5, PAD615=60), {("K3", "PAQ610")}),             # non-integer
    (base_row(PAQ605=1, PAQ610=3, PAD615=9), {("K3", "PAD615")}),                # < 10 min
    (base_row(PAQ605=1, PAQ610=3, PAD615=1440), {("K3", "PAD615")}),             # >= 24 h
    (base_row(PAQ605=1, PAQ610=1, PAD615=10), set()),                           # lower bounds
    (base_row(PAQ605=1, PAQ610=7, PAD615=1439), set()),                         # upper bounds
    (base_row(SMQ020=1, SMK_STATUS=1), set()),                                   # former
    (base_row(SMQ020=1, SMK_STATUS=2, SMD650=20), set()),                        # current
    (base_row(SMQ020=0, SMK_STATUS=2, SMD650=10), {("K1", "SMK_STATUS"), ("K1", "SMD650")}),
    (base_row(SMQ020=1, SMK_STATUS=1, SMD650=10), {("K1", "SMD650")}),
    (base_row(SMQ020=1, SMK_STATUS=2, SMD650=NA), {("K2", "SMD650")}),
    (base_row(SMQ020=1, SMK_STATUS=NA, SMD650=10), {("K2", "SMK_STATUS"), ("K1", "SMD650")}),  # inactive descendant
    (base_row(SMQ020=1, SMK_STATUS=NA, SMD650=NA), {("K2", "SMK_STATUS")}),
    (base_row(SMQ020=1, SMK_STATUS=2, SMD650=96), {("K3", "SMD650")}),
])
def test_cases_formal_and_registry(row, expected):
    assert viol_set(row) == expected
    assert reg_set(row) == expected


def test_exhaustive_smoking_formal_equals_registry():
    for s020, st, cig in itertools.product([0, 1], [NA, 1, 2, 3], [NA, 1, 10, 95, 96, 2.5]):
        row = base_row(SMQ020=s020, SMK_STATUS=st, SMD650=cig)
        assert viol_set(row) == reg_set(row), row


def test_exhaustive_paq_formal_equals_registry():
    for p, d, m in PAQ_GROUPS.values():
        for pv, dv, mv in itertools.product([0, 1], [NA, 1, 7, 8], [NA, 9, 10, 1439, 1440]):
            row = base_row(**{p: pv, d: dv, m: mv})
            assert viol_set(row) == reg_set(row), row


def test_classify_labels():
    rows = [base_row(), base_row(PAQ605=0, PAD615=10), base_row(PAQ605=1, PAQ610=3, PAD615=NA),
            base_row(PAQ605=1, PAQ610=9, PAD615=30), base_row(SMQ020=1, SMK_STATUS=NA, SMD650=10)]
    assert list(classify(pd.DataFrame(rows))) == ["consistent", "OFF-only", "ON-only", "DOM-only", "mixed"]


def test_unknown_codes_never_valid():
    # refused / don't know / NaN are excluded upstream; if they leak, they must fail validation
    for kw in [dict(PAQ605=7), dict(PAQ605=1, PAQ610=77, PAD615=30), dict(PAQ605=1, PAQ610=3, PAD615=9999),
               dict(SMQ020=1, SMK_STATUS=2, SMD650=999), dict(PAD680=9999), dict(PAQ605=1, PAQ610=float("nan"), PAD615=30)]:
        assert not is_valid(pd.DataFrame([base_row(**kw)])).iloc[0], kw


def test_feature_lists():
    assert len(canonical_features(True)) == 22
    assert len(canonical_features(False)) == 19
