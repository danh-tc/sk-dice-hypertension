"""G3 helpers: clip_D, dependence labels, bootstrap, Gower kNN."""
import numpy as np
import pandas as pd
import yaml

from synth import cohort
from sk_dice import knn, models, shortcut, stats
from sk_dice.schema import canonical_features, children

CFG = yaml.safe_load(open("configs/protocol_v1.yaml"))
F = canonical_features(True)


def _row(**kw):
    base = cohort(5, seed=2)[F].iloc[[0]].copy()
    for k, v in kw.items():
        base[k] = v
    return base.reset_index(drop=True)


def test_clip_projects_only_dom_children():
    x = _row(PAQ605=1, PAQ610=9, PAD615=5, PAQ620=0, PAQ625=0, PAD630=0)
    c = shortcut.clip_D(x)
    assert c.loc[0, "PAQ610"] == 7 and c.loc[0, "PAD615"] == 10
    y = _row(PAQ605=0, PAQ610=9, PAD615=5)  # OFF-inc, not DOM: untouched
    assert shortcut.clip_D(y).equals(y)


def test_dependence_and_p1():
    df = cohort(400, seed=4)
    tr, te = models.split(df, 42)
    for enc in ("zero", "median", "nan"):
        f = models.fit("rf", enc, 42, df.loc[tr], F, children(True), CFG["classifiers"])
        assert shortcut.check_P1(f, df[F]) <= 1e-12
        x = _row(PAQ605=0, PAQ610=3, PAD615=30, PAQ620=1, PAQ625=0, PAD630=0)
        d = shortcut.dependence(f, x).iloc[0]
        assert d["OFF"] and d["ON"] and not d["DOM"]
        if enc == "zero":
            assert np.isnan(d["p_on"])  # ON not identifiable under zero
        assert bool(d["OFF_dep"]) == bool(d["p_off"] >= 0.5)


def test_ratio_ci_cluster_bootstrap():
    df = pd.DataFrame({"SEQN": [1, 1, 2, 3, 4], "n": [1, 1, 0, 1, 0], "d": [1, 1, 1, 1, 1]})
    r = stats.ratio_ci(df, "n", "d", levels=(0.95,), B=500)
    assert r["est"] == 0.6 and r["n_clusters"] == 4 and 0 <= r["lo_0.9500"] <= 0.6 <= r["hi_0.9500"] <= 1
    rd = stats.ratio_diff_ci(df.assign(m=0), "n", "d", "m", "d", B=200)
    assert abs(rd["est"] - 0.6) < 1e-12


def test_auroc_rank():
    assert stats.auroc(np.array([0.1, 0.2, 0.8, 0.9]), np.array([0, 0, 1, 1])) == 1.0
    assert stats.auroc(np.array([1, 1, 1, 1.0]), np.array([0, 1, 0, 1])) == 0.5


def test_gower_nan_rules():
    R = np.array([[0.0, np.nan], [1.0, 2.0]])
    rng = knn.encoded_ranges(R)
    Q = np.array([[0.0, np.nan]])
    D = knn.gower(Q, R, rng, penalty=1.0)
    assert D[0, 0] == 0.0  # both NaN -> 0
    assert np.isclose(D[0, 1], (1.0 + 1.0) / 2)  # |0-1|/1 + one-NaN penalty 1
    assert np.isclose(knn.gower(Q, R, rng, penalty=0.5)[0, 1], 0.75)
