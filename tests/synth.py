"""Synthetic canonical cohort that satisfies V (for tests only)."""
import numpy as np
import pandas as pd

from sk_dice.schema import PAQ_GROUPS


def cohort(n=400, seed=0, smoking=True):
    r = np.random.default_rng(seed)
    d = {"SEQN": np.arange(100000, 100000 + n), "RIDAGEYR": r.integers(18, 81, n), "RIAGENDR": r.integers(1, 3, n),
         "BMXBMI": np.round(r.uniform(16, 50, n), 1), "PAD680": r.integers(0, 1200, n)}
    for p, dd, m in PAQ_GROUPS.values():
        on = r.random(n) < 0.4
        d[p] = on.astype(int)
        d[dd] = np.where(on, r.integers(1, 8, n), 0)
        d[m] = np.where(on, r.integers(10, 600, n), 0)
    if smoking:
        ever = r.random(n) < 0.45
        cur = ever & (r.random(n) < 0.4)
        d["SMQ020"] = ever.astype(int)
        d["SMK_STATUS"] = np.where(cur, 2, np.where(ever, 1, 0))
        d["SMD650"] = np.where(cur, r.integers(1, 40, n), 0)
    df = pd.DataFrame(d)
    logit = 0.05 * (df.RIDAGEYR - 50) + 0.1 * (df.BMXBMI - 28) - 0.004 * df.PAD615 + 0.001 * df.PAD680
    df["y"] = (r.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    return df
