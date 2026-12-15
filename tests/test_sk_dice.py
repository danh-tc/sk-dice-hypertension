"""G4 engineering checks for SK-DiCE (03 §G4)."""
import numpy as np
import pytest
import yaml

from synth import cohort
from sk_dice import models
from sk_dice.generators import DiceRunner, KnowledgeMap
from sk_dice.rules import violations
from sk_dice.schema import PAQ_PARENTS, canonical_features, children
from sk_dice.space import Space
from test_generators import Spy

pytest.importorskip("dice_ml")
CFG = yaml.safe_load(open("configs/protocol_v1.yaml"))
F = canonical_features(True)


@pytest.fixture(scope="module")
def setup():
    df = cohort(500, seed=1)
    tr, te = models.split(df, 42)
    train, test = df.loc[tr], df.loc[te]
    f = models.fit("xgb", "median", 42, train, F, children(True), CFG["classifiers"])
    sp = Space(True, train)
    qs = test[F].to_numpy(float)[f.proba(test[F]) >= 0.5][:4]
    return f, sp, train, qs, df


def run(f, sp, train, g, x, seed=42_000_011, cap=1600):
    R = DiceRunner(f, sp, train, g, cap)
    s = Spy(R)
    return R.run(x, seed), s


def test_T_identity_on_V_and_fixes_everything(setup):
    f, sp, train, qs, df = setup
    T = KnowledgeMap(sp, ("K1", "K2", "K3"), 1)
    Xv = df[F].to_numpy(float)
    assert np.array_equal(T(Xv), Xv)  # T(x) = x on V (factual rows are valid)
    rng = np.random.default_rng(0)
    X = Xv[:200].copy()
    for j in [sp.idx[c] for c in children(True)]:
        X[:, j] = rng.integers(0, 1500, len(X)) * (rng.random(len(X)) < 0.6)
    X[:, sp.idx["SMK_STATUS"]] = rng.integers(0, 3, len(X))
    Y = T(X)
    assert sp.valid(Y).all()
    keep = [sp.idx[c] for c in F if c not in children(True)]  # parents, root, free, immutables unchanged
    assert np.array_equal(Y[:, keep], X[:, keep])
    assert np.array_equal(T(X), Y)  # memoised / deterministic


def test_sk_dice_cfs_and_log_satisfy_K1_K3(setup):
    f, sp, train, qs, _ = setup
    for x in qs:
        o, _ = run(f, sp, train, "sk_dice", x)
        assert o["status"] == "ok", o["error"]
        L = o["ledger"]
        assert sp.valid(L.log_X).all()
        if len(o["states"]):
            assert sp.valid(o["states"]).all()
            if not L.exhausted:  # every returned CF = T(x~) must be an evaluated, desired-class row of the log
                assert L.verified(o["states"]).all()


def test_same_raw_stream_as_matched_baselines(setup):
    """Common-prefix equality: the generators may stop at different rounds (DiCE's own stopping rule depends on
    how many valid CFs were found), so the raw streams are compared on the batches all three generated."""
    f, sp, train, qs, _ = setup
    _, s_m = run(f, sp, train, "dice_random_m", qs[0])
    _, s_k = run(f, sp, train, "sk_dice", qs[0])
    _, s_f = run(f, sp, train, "dice_filter", qs[0])
    n = min(len(s_m.batches), len(s_k.batches), len(s_f.batches)) - 1
    assert n >= 2
    for a, b, c in zip(s_m.batches[:n], s_k.batches[:n], s_f.batches[:n]):
        assert np.array_equal(a, b) and np.array_equal(a, c)


def test_matched_configuration_identical(setup):
    f, sp, train, qs, _ = setup
    Rm, Rk, Rf = (DiceRunner(f, sp, train, g, 1600) for g in ("dice_random_m", "sk_dice", "dice_filter"))
    for R in (Rk, Rf):
        assert R.explainer.data_interface.permitted_range == Rm.explainer.data_interface.permitted_range
        assert R.space.mutable == Rm.space.mutable


def test_parent_marginals_unchanged_by_T(setup):
    f, sp, train, qs, _ = setup
    o, s = run(f, sp, train, "sk_dice", qs[1])
    pj = [sp.idx[p] for p in PAQ_PARENTS] + [sp.idx["BMXBMI"], sp.idx["PAD680"], sp.idx["SMQ020"]]
    raw = np.concatenate(s.batches[:-1])
    mapped = o["kmap"](raw)
    assert np.array_equal(raw[:, pj], mapped[:, pj])


def test_deterministic(setup):
    f, sp, train, qs, _ = setup
    a, _ = run(f, sp, train, "sk_dice", qs[2])
    b, _ = run(f, sp, train, "sk_dice", qs[2])
    assert np.array_equal(a["states"], b["states"]) and np.array_equal(a["ledger"].log_X, b["ledger"].log_X)


def test_ablations_violate_only_expected_rules(setup):
    f, sp, train, qs, _ = setup
    for g, allowed in (("sk_dice_k1", {"K2", "K3"}), ("sk_dice_k12", {"K3"})):
        for x in qs[:2]:
            o, _ = run(f, sp, train, g, x)
            v = violations(sp.frame(o["ledger"].log_X))
            kinds = {c.split("|")[1] for c in v.columns if v[c].any()}
            assert kinds <= allowed, (g, kinds)


def test_budget_through_ledger(setup):
    f, sp, train, qs, _ = setup
    o, _ = run(f, sp, train, "sk_dice", qs[0], cap=50)
    assert o["ledger"].used <= 50 and len(o["ledger"].log_p) == o["ledger"].used
