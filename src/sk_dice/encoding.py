"""Encoders E_r^nu (protocol v1.0 §3.3).

r in {zero, median, nan}; nu in {child, off_mask, on_literal}.
Model input: canonical features with SMK_STATUS replaced by one-hot SMK_FORMER, SMK_CURRENT.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .rules import activation
from .schema import CATEGORICAL_CHILDREN, NA

ENCODINGS = ("zero", "median", "nan")
NA_RULES = ("child", "off_mask", "on_literal")


class Encoder:
    def __init__(self, encoding: str, features: list[str], children: list[str]):
        if encoding not in ENCODINGS:
            raise ValueError(encoding)
        self.encoding, self.features, self.children = encoding, list(features), list(children)
        self.fill_: dict[str, object] | None = None

    # ---- fit: medians / modes on TRAIN only (valid, non-NA child values) ----
    def fit(self, X: pd.DataFrame) -> "Encoder":
        fill = {}
        for c in self.children:
            vals = X.loc[X[c] != NA, c]
            if c in CATEGORICAL_CHILDREN:
                if self.encoding == "median":
                    fill[c] = int(vals.mode().sort_values().iloc[0])
            elif self.encoding == "median":
                fill[c] = float(np.median(vals))
        self.fill_ = fill
        return self

    def output_columns(self) -> list[str]:
        cols = []
        for f in self.features:
            if f in CATEGORICAL_CHILDREN:
                cols += list(CATEGORICAL_CHILDREN[f].values())
            else:
                cols.append(f)
        return cols

    def _na_value(self, c):
        if self.encoding == "zero":
            return 0.0
        if self.encoding == "nan":
            return np.nan
        return self.fill_[c]

    def transform(self, X: pd.DataFrame, na_rule: str = "child") -> pd.DataFrame:
        if self.fill_ is None:
            raise RuntimeError("fit first")
        if na_rule not in NA_RULES:
            raise ValueError(na_rule)
        act = activation(X)
        out = {}
        for f in self.features:
            v = X[f].astype(float)
            if f not in self.children:
                out[f] = v
                continue
            is_na = v == NA
            if na_rule == "child":
                enc_na = is_na
            elif na_rule == "off_mask":
                enc_na = is_na | ~act[f]
            else:  # on_literal: NA only if NA and inactive; NA & active -> literal
                enc_na = is_na & ~act[f]
            literal = is_na & ~enc_na  # only possible under on_literal
            if f in CATEGORICAL_CHILDREN:
                for code, col in CATEGORICAL_CHILDREN[f].items():
                    col_v = (v == code).astype(float)
                    if self.encoding == "zero":
                        na_v = 0.0
                    elif self.encoding == "nan":
                        na_v = np.nan
                    else:
                        na_v = float(self.fill_[f] == code)
                    col_v = col_v.where(~enc_na, na_v)
                    col_v = col_v.where(~literal, 0.0)  # literal = all-zero one-hot
                    out[col] = col_v
            else:
                e = v.where(~enc_na, self._na_value(f))
                e = e.where(~literal, 0.0)  # literal 0
                out[f] = e
        return pd.DataFrame(out, index=X.index)[self.output_columns()]
