"""Canonical search space helpers (protocol v1.0 §3.5, §6): mutable features, L1, action groups."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .rules import is_valid
from .schema import PAQ_GROUPS, canonical_features

IMMUTABLE = ("RIDAGEYR", "RIAGENDR", "SMQ020")
PRECISION = {"BMXBMI": 1}  # every other canonical feature is an integer code


class Space:
    def __init__(self, use_smoking: bool, train: pd.DataFrame):
        self.features = canonical_features(use_smoking)
        self.mutable = [f for f in self.features if f not in IMMUTABLE]
        self.idx = {f: i for i, f in enumerate(self.features)}
        Xtr = train[self.features].to_numpy(float)
        self.lo, self.hi = Xtr.min(axis=0), Xtr.max(axis=0)
        rng = self.hi - self.lo
        self.range = np.where(rng > 0, rng, 1.0)
        self.mut_idx = np.array([self.idx[f] for f in self.mutable])
        self.cat_idx = [self.idx[f] for f in ("SMK_STATUS",) if f in self.idx]
        groups = {"BMI": ["BMXBMI"], "PAD680": ["PAD680"]}
        groups.update({g: list(v) for g, v in PAQ_GROUPS.items()})
        if use_smoking:
            groups["SMOKING"] = ["SMK_STATUS", "SMD650"]
        self.groups = {g: [self.idx[f] for f in fs] for g, fs in groups.items()}

    def frame(self, X: np.ndarray) -> pd.DataFrame:
        return pd.DataFrame(np.atleast_2d(np.asarray(X, float)), columns=self.features)

    def l1(self, x: np.ndarray, X: np.ndarray) -> np.ndarray:
        """Range-normalised canonical L1 over mutable features; categorical SMK_STATUS change costs 1."""
        X = np.atleast_2d(np.asarray(X, float))
        x = np.asarray(x, float)
        d = np.abs(X - x) / self.range
        for j in self.cat_idx:
            d[:, j] = (X[:, j] != x[j]).astype(float)
        return d[:, self.mut_idx].sum(axis=1)

    def n_groups_changed(self, x: np.ndarray, X: np.ndarray) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, float))
        ch = X != np.asarray(x, float)
        return np.sum([ch[:, ix].any(axis=1) for ix in self.groups.values()], axis=0)

    def valid(self, X: np.ndarray) -> np.ndarray:
        return is_valid(self.frame(X)).to_numpy()
