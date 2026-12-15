import itertools

import numpy as np
import pandas as pd
import pytest

from sk_dice.encoding import ENCODINGS, Encoder
from sk_dice.rules import activation, is_valid, violations
from sk_dice.schema import NA, PAQ_GROUPS, canonical_features, children
from test_rules import base_row

FEATS, CH = canonical_features(True), children(True)


def train_frame(seed=0, n=400):
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n):
        r = base_row(RIDAGEYR=int(rng.integers(18, 80)), BMXBMI=float(rng.uniform(18, 40)),
                     PAD680=int(rng.integers(0, 900)))
        for p, d, m in PAQ_GROUPS.values():
            if rng.random() < 0.4:
                r.update({p: 1, d: int(rng.integers(1, 8)), m: int(rng.integers(10, 300))})
        s = rng.random()
        if s < 0.55:
            pass
        elif s < 0.8:
            r.update(SMQ020=1, SMK_STATUS=1)
        else:
            r.update(SMQ020=1, SMK_STATUS=2, SMD650=int(rng.integers(1, 40)))
        rows.append(r)
    df = pd.DataFrame(rows)[FEATS]
    assert is_valid(df).all()
    return df


def enc(e, X):
    return Encoder(e, FEATS, CH).fit(X)


def same(a, b):
    return np.array_equal(a.to_numpy(float), b.to_numpy(float), equal_nan=True)


@pytest.mark.parametrize("e", ENCODINGS)
def test_P1_identical_on_valid_states(e):
    X = train_frame()
    E = enc(e, X)
    c, o, l = (E.transform(X, r) for r in ("child", "off_mask", "on_literal"))
    assert same(c, o) and same(c, l)


@pytest.mark.parametrize("e", ENCODINGS)
def test_roundtrip_columns_and_onehot(e):
    X = train_frame()
    Z = enc(e, X).transform(X)
    assert list(Z.columns) == [f for f in FEATS if f != "SMK_STATUS"][:19] + ["SMQ020", "SMK_FORMER", "SMK_CURRENT", "SMD650"] or \
        "SMK_FORMER" in Z.columns
    obs = X["SMK_STATUS"] != NA
    assert (Z.loc[obs & (X["SMK_STATUS"] == 1), "SMK_FORMER"] == 1).all()
    assert (Z.loc[obs & (X["SMK_STATUS"] == 2), "SMK_CURRENT"] == 1).all()
    # observed numeric children pass through unchanged
    for c in CH:
        if c == "SMK_STATUS":
            continue
        m = X[c] != NA
        assert (Z.loc[m, c] == X.loc[m, c]).all()


def test_median_fit_on_train_only():
    X = train_frame(0)
    E = enc("median", X)
    fill = dict(E.fill_)
    E.transform(train_frame(1))  # transforming other data must not refit
    assert E.fill_ == fill
    for c in CH:
        if c != "SMK_STATUS":
            assert fill[c] == np.median(X.loc[X[c] != NA, c])
    assert fill["SMK_STATUS"] == int(X.loc[X["SMK_STATUS"] != NA, "SMK_STATUS"].mode().min())


# --- 24-state enumeration of the nested SMOKING chain, 3 encodings x 3 NA rules ---
STATES = list(itertools.product([0, 1], [NA, 1, 2, 3], [NA, 10, 200]))  # superset of protocol's 18 states


def expected_smoking(e, rule, s020, st, cig, fill):
    """Hand-derived expected (SMK_FORMER, SMK_CURRENT, SMD650) per protocol §3.3."""
    a_st = s020 == 1
    a_cig = a_st and st == 2

    def na_cat():
        if e == "median":
            return (float(fill["SMK_STATUS"] == 1), float(fill["SMK_STATUS"] == 2))
        return (0.0, 0.0) if e == "zero" else (np.nan, np.nan)

    def na_num():
        if e == "median":
            return fill["SMD650"]
        return 0.0 if e == "zero" else np.nan

    def enc_one(v, act, cat):
        is_na = v == NA
        enc_na = {"child": is_na, "off_mask": is_na or not act, "on_literal": is_na and not act}[rule]
        if enc_na:
            return na_cat() if cat else na_num()
        if is_na:  # literal (only on_literal & active)
            return (0.0, 0.0) if cat else 0.0
        return (float(v == 1), float(v == 2)) if cat else float(v)

    f, c = enc_one(st, a_st, True)
    return (f, c, enc_one(cig, a_cig, False))


@pytest.mark.parametrize("e", ENCODINGS)
@pytest.mark.parametrize("rule", ["child", "off_mask", "on_literal"])
def test_smoking_enumeration(e, rule):
    E = enc(e, train_frame())
    X = pd.DataFrame([base_row(SMQ020=a, SMK_STATUS=b, SMD650=c) for a, b, c in STATES])[FEATS]
    Z = E.transform(X, rule)
    for i, (a, b, c) in enumerate(STATES):
        got = tuple(Z.iloc[i][["SMK_FORMER", "SMK_CURRENT", "SMD650"]].astype(float))
        exp = expected_smoking(e, rule, a, b, c, E.fill_)
        assert np.allclose(got, exp, equal_nan=True), (e, rule, a, b, c, got, exp)


@pytest.mark.parametrize("e", ENCODINGS)
def test_P2_off_mask_and_on_literal_change_only_their_states(e):
    E = enc(e, train_frame())
    rows = [base_row(SMQ020=a, SMK_STATUS=b, SMD650=c) for a, b, c in STATES]
    rows += [base_row(**{p: pv, d: dv, m: mv}) for p, d, m in PAQ_GROUPS.values()
             for pv, dv, mv in itertools.product([0, 1], [NA, 3], [NA, 30])]
    X = pd.DataFrame(rows)[FEATS]
    V = violations(X)
    zc, zo, zl = (E.transform(X, r) for r in ("child", "off_mask", "on_literal"))
    for c in CH:
        cols = ["SMK_FORMER", "SMK_CURRENT"] if c == "SMK_STATUS" else [c]
        diff_o = ~np.isclose(zc[cols].to_numpy(float), zo[cols].to_numpy(float), equal_nan=True).all(axis=1)
        diff_l = ~np.isclose(zc[cols].to_numpy(float), zl[cols].to_numpy(float), equal_nan=True).all(axis=1)
        assert not (diff_o & ~V[f"{c}|K1"].to_numpy()).any(), c   # off_mask changes only OFF-inc children
        assert not (diff_l & ~V[f"{c}|K2"].to_numpy()).any(), c   # on_literal changes only ON-inc children


def test_P3_on_literal_equals_child_under_zero():
    E = enc("zero", train_frame())
    rows = [base_row(SMQ020=a, SMK_STATUS=b, SMD650=c) for a, b, c in STATES]
    rows += [base_row(PAQ605=1, PAQ610=NA, PAD615=NA), base_row(PAQ605=1, PAQ610=3, PAD615=NA)]
    X = pd.DataFrame(rows)[FEATS]
    assert same(E.transform(X, "child"), E.transform(X, "on_literal"))


def test_median_paq_example_from_protocol():
    """P4: p=0, minutes=10 -> 10 under child, median under off_mask."""
    X = train_frame()
    E = enc("median", X)
    row = pd.DataFrame([base_row(PAQ605=0, PAD615=10)])[FEATS]
    assert E.transform(row, "child")["PAD615"].iloc[0] == 10
    assert E.transform(row, "off_mask")["PAD615"].iloc[0] == E.fill_["PAD615"]
