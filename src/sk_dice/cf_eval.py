"""Per-run outputs (protocol v1.0 §3.4, §6.1, §7.1): verification, primary CF, incumbents."""
from __future__ import annotations

import numpy as np

from .space import Space


def summarize(space: Space, x: np.ndarray, out: dict) -> dict:
    led = out["ledger"]
    S = out["states"]
    n_ret = int(S.shape[0])
    ver = led.verified(S) if n_ret else np.zeros(0, bool)
    rec = {"status": out["status"], "error": out["error"], "seconds": round(out["seconds"], 4),
           "n_returned": n_ret, "n_verified": int(ver.sum()), "unverified_outputs": int(n_ret - ver.sum()),
           **led.stats()}
    V = S[ver]
    rec["verified_states"] = V
    if len(V):
        d = space.l1(x, V)
        i = int(np.argmin(d))  # tie -> return order
        prim = V[i]
        rec.update(has_cf=True, primary=prim, primary_l1=float(d[i]),
                   primary_groups=int(space.n_groups_changed(x, prim[None])[0]),
                   primary_valid=bool(space.valid(prim[None])[0]),
                   any_valid=bool(space.valid(V).any()))
    else:
        rec.update(has_cf=False, primary=None, primary_l1=np.nan, primary_groups=np.nan,
                   primary_valid=None, any_valid=None)
    inc = led.incumbent(lambda X: space.l1(x, X))
    sinc = led.incumbent(lambda X: space.l1(x, X), mask_fn=space.valid)
    rec["incumbent"] = None if inc is None else inc[1]
    rec["incumbent_l1"] = np.nan if inc is None else inc[2]
    rec["sem_incumbent"] = None if sinc is None else sinc[1]
    rec["sem_incumbent_l1"] = np.nan if sinc is None else sinc[2]
    return rec
