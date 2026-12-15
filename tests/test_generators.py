"""DiCE generators through the ledger (G2), incl. matched-search invariants (00 §6.3)."""
import numpy as np
import pytest
import yaml

from synth import cohort
from sk_dice import models
from sk_dice.cf_eval import summarize
from sk_dice.generators import GENERATORS, DiceRunner
from sk_dice.schema import canonical_features, children
from sk_dice.space import Space

pytest.importorskip("dice_ml")
CFG = yaml.safe_load(open("configs/protocol_v1.yaml"))


@pytest.fixture(scope="module")
def setup():
    df = cohort(500, seed=1)
    tr, te = models.split(df, 42)
    train, test = df.loc[tr], df.loc[te]
    F, C = canonical_features(True), children(True)
    f = models.fit("rf", "median", 42, train, F, C, CFG["classifiers"])
    sp = Space(True, train)
    p = f.proba(test[F])
    qs = test[F].to_numpy(float)[p >= 0.5][:3]
    return f, sp, train, qs


class Spy:
    """Record every raw batch the DiCE wrapper sends (before the ledger)."""

    def __init__(self, runner):
        self.batches = []
        w = runner.wrapper
        orig = w.predict_proba

        def pp(X):
            self.batches.append(w._X(X).copy())
            return orig(X)

        w.predict_proba = pp


def run(f, sp, train, g, x, cap=1600, seed=42_000_007):
    R = DiceRunner(f, sp, train, g, cap)
    s = Spy(R)
    return R, R.run(x, seed), s


def test_all_generators_run_and_respect_cap(setup):
    f, sp, train, qs = setup
    for g in GENERATORS:
        for cap in (50, 1600):
            _, o, _ = run(f, sp, train, g, qs[0], cap)
            assert o["status"] == "ok", o["error"]
            L = o["ledger"]
            assert L.used <= cap and len(L.log_p) == L.used
            rec = summarize(sp, qs[0], o)
            assert rec["n_verified"] + rec["unverified_outputs"] == rec["n_returned"]
            if rec["has_cf"]:
                assert f.proba(sp.frame(rec["primary"]))[0] < 0.5


def test_immutables_fixed(setup):
    f, sp, train, qs = setup
    imm = [sp.idx[c] for c in ("RIDAGEYR", "RIAGENDR", "SMQ020")]
    for g in GENERATORS:
        _, o, _ = run(f, sp, train, g, qs[1])
        X = o["ledger"].log_X
        assert np.all(X[:, imm] == qs[1][imm])


def test_matched_same_raw_candidate_stream(setup):
    """dice_random_m and dice_filter see the identical raw candidate sequence (same sampler, range, seed)."""
    f, sp, train, qs = setup
    _, _, sm = run(f, sp, train, "dice_random_m", qs[0])
    _, _, sf = run(f, sp, train, "dice_filter", qs[0])
    n = min(len(sm.batches), len(sf.batches)) - 1  # last batch = final re-prediction of chosen CFs
    assert n >= 2
    for a, b in zip(sm.batches[:n], sf.batches[:n]):
        assert np.array_equal(a, b)


def test_dice_random_vs_matched_differ_only_after_search(setup):
    f, sp, train, qs = setup
    _, _, s1 = run(f, sp, train, "dice_random", qs[0])
    _, _, s2 = run(f, sp, train, "dice_random_m", qs[0])
    n = min(len(s1.batches), len(s2.batches)) - 1
    for a, b in zip(s1.batches[:n], s2.batches[:n]):
        assert np.array_equal(a, b)


def test_filter_never_evaluates_invalid(setup):
    f, sp, train, qs = setup
    _, o, _ = run(f, sp, train, "dice_filter", qs[2])
    X = o["ledger"].log_X
    assert sp.valid(X).all()


def test_genetic_kdtree_is_setup_cost(setup):
    f, sp, train, qs = setup
    R = DiceRunner(f, sp, train, "dice_genetic", 1600)
    o1 = R.run(qs[0], 1)
    o2 = R.run(qs[1], 2)
    assert R.setup_rows_model == len(train)
    assert o1["ledger"].setup_rows == len(train) and o2["ledger"].setup_rows == 0  # cached per model
    assert o1["ledger"].used < len(train)


def test_deterministic(setup):
    f, sp, train, qs = setup
    for g in ("dice_random", "dice_genetic"):
        a = run(f, sp, train, g, qs[0])[1]
        b = run(f, sp, train, g, qs[0])[1]
        assert np.array_equal(a["states"], b["states"]) and a["ledger"].used == b["ledger"].used
