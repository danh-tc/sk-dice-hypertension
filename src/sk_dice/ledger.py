"""BudgetLedger (protocol v1.0 §6.1).

Every model evaluation of a generator for one query goes through one ledger with cap B.
- `evaluate(X)` returns P(y=1) per row and never raises to stop a generator because of the cap.
  Rows rejected by `accept_fn` (dice_filter) get p = 1.0, are not counted and are not logged.
  Of the remaining rows only the first r = B - used are evaluated; the rest get p = 1.0,
  are counted as `unevaluated` and set `exhausted`.
- `setup(X)` evaluates rows for query-independent initialisation (e.g. the DiCE Genetic KD-tree):
  counted separately, never logged, never capped.
- Verified output: a returned state counts only if it is in the log with p < 0.5.
- Incumbent: argmin distance over logged rows with p < 0.5 (tie -> earliest).

Non-termination guard (DEVIATIONS.md entry 2): after the cap, some generators can loop forever
because every call now returns p = 1.0 (DiCE Genetic's random-init loop waits for a valid row).
Once `post_cap_rows` exceeds `stall_rows` the ledger raises `GeneratorStalled`. The guard is set far
above any finite post-cap work of the frozen configurations, so it only stops runs that could not end.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

THRESHOLD = 0.5
KEY_DECIMALS = 4  # state identity at 1e-4: absorbs DiCE Genetic float32 casts (21.20000076 == 21.2);
#                   canonical grid is 0.1 (BMI) / 1 (codes), so distinct states never collide


class GeneratorStalled(RuntimeError):
    """Raised only by the non-termination guard, never because the cap was reached."""


def state_key(x: np.ndarray) -> bytes:
    return np.round(np.asarray(x, dtype=float), KEY_DECIMALS).tobytes()


class BudgetLedger:
    def __init__(self, model_fn: Callable[[np.ndarray], np.ndarray], cap: int,
                 accept_fn: Callable[[np.ndarray], np.ndarray] | None = None,
                 stall_rows: int = 100_000):
        if cap < 0:
            raise ValueError("cap must be >= 0")
        self.model_fn, self.cap, self.accept_fn, self.stall_rows = model_fn, int(cap), accept_fn, stall_rows
        self.used = 0
        self.rejected = 0
        self.unevaluated = 0
        self.post_cap_rows = 0
        self.setup_rows = 0
        self.batches = 0
        self._X: list[np.ndarray] = []
        self._p: list[np.ndarray] = []
        self._valid_keys: set[bytes] | None = None

    # ------------------------------------------------------------------ evaluation
    @property
    def exhausted(self) -> bool:
        return self.used >= self.cap

    def evaluate(self, X) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, dtype=float))
        n = X.shape[0]
        self.batches += 1
        p = np.ones(n, dtype=float)
        if n == 0:
            return p
        ok = np.ones(n, dtype=bool) if self.accept_fn is None else np.asarray(self.accept_fn(X), dtype=bool)
        idx = np.flatnonzero(ok)
        self.rejected += n - idx.size
        r = self.cap - self.used
        k = max(0, min(idx.size, r))
        if k:
            ev = idx[:k]
            pk = np.asarray(self.model_fn(X[ev]), dtype=float).reshape(-1)
            if pk.size != k:
                raise ValueError("model_fn returned wrong number of rows")
            p[ev] = pk
            self.used += k
            self._X.append(X[ev].copy())
            self._p.append(pk.copy())
            self._valid_keys = None
        rest = idx.size - k
        if rest:
            self.unevaluated += rest
            self.post_cap_rows += rest
            if self.post_cap_rows > self.stall_rows:
                raise GeneratorStalled(f"generator still calling the model after cap ({self.post_cap_rows} rows)")
        return p

    def setup(self, X) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, dtype=float))
        self.setup_rows += X.shape[0]
        return np.asarray(self.model_fn(X), dtype=float).reshape(-1)

    # ------------------------------------------------------------------ log access
    @property
    def log_X(self) -> np.ndarray:
        if not self._X:
            return np.zeros((0, 0))
        return np.concatenate(self._X, axis=0)

    @property
    def log_p(self) -> np.ndarray:
        return np.concatenate(self._p) if self._p else np.zeros(0)

    def _keys(self) -> set[bytes]:
        if self._valid_keys is None:
            X, p = self.log_X, self.log_p
            self._valid_keys = {state_key(x) for x, pi in zip(X, p) if pi < THRESHOLD}
        return self._valid_keys

    def verified(self, states) -> np.ndarray:
        """True where a returned state was evaluated within budget with p < 0.5."""
        S = np.atleast_2d(np.asarray(states, dtype=float))
        if S.shape[0] == 0 or S.size == 0:
            return np.zeros(0, dtype=bool)
        keys = self._keys()
        return np.array([state_key(s) in keys for s in S], dtype=bool)

    def incumbent(self, dist_fn: Callable[[np.ndarray], np.ndarray],
                  mask_fn: Callable[[np.ndarray], np.ndarray] | None = None):
        """(index, state, distance) of the nearest logged row with p < 0.5 (optionally also in mask)."""
        X, p = self.log_X, self.log_p
        if X.shape[0] == 0:
            return None
        ok = p < THRESHOLD
        if mask_fn is not None and ok.any():
            ok &= np.asarray(mask_fn(X), dtype=bool)
        if not ok.any():
            return None
        d = np.where(ok, dist_fn(X), np.inf)
        i = int(np.argmin(d))  # first minimum = earliest t
        return i, X[i].copy(), float(d[i])

    def stats(self) -> dict:
        return {"used": self.used, "cap": self.cap, "exhausted": bool(self.exhausted), "rejected": self.rejected,
                "unevaluated": self.unevaluated, "setup_rows": self.setup_rows, "batches": self.batches}
