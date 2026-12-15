"""DiCE generators for G2 (protocol v1.0 §6, §6.3).

DiCE searches the canonical space; every canonical feature is declared continuous with its decimal
precision (BMXBMI: 1, others integer), so DiCE samples integer codes in the train [min, max] range
(SMK_STATUS in {0,1,2} = observed train values incl. ⊥). The DiCE model wrapper sends each batch to
the query's BudgetLedger; the ledger applies E_r^child and the classifier. No decode, no repair.

Generators:
- dice_random   : method="random", sample_size=100, post-hoc sparsity default.
- dice_genetic  : method="genetic", KD-tree init (default), release mutation, post-hoc default.
                  The KD-tree's train predictions are SETUP cost (ledger.setup), computed once per model.
- dice_random_m : DiCE random, matched configuration: same sampler/range/seed, post-hoc OFF.
- dice_filter   : dice_random_m + acceptance test: rows not in V get p = 1.0 without a model call.
"""
from __future__ import annotations

import contextlib
import io
import random
import time
import warnings

import numpy as np
import pandas as pd

from .ledger import BudgetLedger, GeneratorStalled
from .space import PRECISION, Space

GENERATORS = ("dice_random", "dice_genetic", "dice_random_m", "dice_filter")
SAMPLE_SIZE = 100


class LedgerModel:
    """sklearn-style classifier for DiCE. predict_proba goes through the current ledger."""

    _estimator_type = "classifier"

    def __init__(self, features):
        self.features = list(features)
        self.classes_ = np.array([0, 1])
        self.ledger: BudgetLedger | None = None
        self.setup_mode = False

    def _X(self, X) -> np.ndarray:
        if isinstance(X, pd.DataFrame):
            X = X[self.features]
        return np.atleast_2d(np.asarray(X, dtype=float))

    def predict_proba(self, X):
        X = self._X(X)
        p = self.ledger.setup(X) if self.setup_mode else self.ledger.evaluate(X)
        return np.column_stack([1.0 - p, p])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class DiceRunner:
    """One per (fitted model, generator). Builds the DiCE explainer once; `run` per query."""

    def __init__(self, fitted, space: Space, train: pd.DataFrame, generator: str, cap: int, total_cfs: int = 4):
        import dice_ml
        if generator not in GENERATORS:
            raise ValueError(generator)
        self.fitted, self.space, self.generator, self.cap, self.total_cfs = fitted, space, generator, cap, total_cfs
        feats = space.features
        df = train[feats].astype(float).copy()
        df["y"] = train["y"].astype(int).to_numpy()
        prec = {f: PRECISION.get(f, 0) for f in feats}
        data = dice_ml.Data(dataframe=df, continuous_features=list(feats), outcome_name="y",
                            continuous_features_precision=prec)
        self.wrapper = LedgerModel(feats)
        model = dice_ml.Model(model=self.wrapper, backend="sklearn", model_type="classifier")
        method = "genetic" if generator == "dice_genetic" else "random"
        self.explainer = dice_ml.Dice(data, model, method=method)
        self.setup_rows_model = 0
        if method == "genetic":
            self._patch_kdtree()

    # KD-tree predictions on train are query-independent setup cost; cache once per model.
    def _patch_kdtree(self):
        orig = self.explainer.build_KD_tree
        cache = {}

        def build(data_df_copy, desired_range, desired_class, predicted_outcome_name):
            key = (str(desired_class), predicted_outcome_name)
            if key not in cache:
                self.wrapper.setup_mode = True
                try:
                    before = self.wrapper.ledger.setup_rows
                    cache[key] = orig(data_df_copy, desired_range, desired_class, predicted_outcome_name)
                    self.setup_rows_model += self.wrapper.ledger.setup_rows - before
                finally:
                    self.wrapper.setup_mode = False
            return cache[key]

        self.explainer.build_KD_tree = build

    def _model_fn(self, X: np.ndarray) -> np.ndarray:
        return self.fitted.proba(self.space.frame(X), "child")

    def new_ledger(self) -> BudgetLedger:
        accept = self.space.valid if self.generator == "dice_filter" else None
        return BudgetLedger(self._model_fn, self.cap, accept_fn=accept)

    def run(self, x_query: np.ndarray, rng_seed: int) -> dict:
        """Never raises. Returns returned CF states, the ledger and status."""
        ledger = self.new_ledger()
        self.wrapper.ledger = ledger
        q = self.space.frame(x_query)
        kw = dict(total_CFs=self.total_cfs, desired_class=0, features_to_vary=list(self.space.mutable), verbose=False)
        if self.generator in ("dice_random", "dice_random_m", "dice_filter"):
            kw.update(sample_size=SAMPLE_SIZE, random_seed=int(rng_seed))
        if self.generator in ("dice_random_m", "dice_filter"):
            kw["posthoc_sparsity_param"] = None
        np.random.seed(int(rng_seed) % (2**32 - 1))
        random.seed(int(rng_seed))
        status, err = "ok", ""
        states = np.zeros((0, len(self.space.features)))
        t0 = time.perf_counter()
        try:
            with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                warnings.simplefilter("ignore")
                res = self.explainer.generate_counterfactuals(q, **kw)
            ex = res.cf_examples_list[0]
            df = ex.final_cfs_df_sparse if ex.final_cfs_df_sparse is not None else ex.final_cfs_df
            if df is not None and len(df):
                states = df[self.space.features].to_numpy(float)
        except GeneratorStalled as e:
            status, err = "stalled_after_cap", str(e)[:200]
        except Exception as e:
            if "No counterfactuals found" in str(e):  # DiCE's normal no-CF outcome (raised by dice-ml 0.12)
                status = "ok"
            else:  # logged, counted as runtime error, output = none
                status, err = "error", f"{type(e).__name__}: {str(e)[:200]}"
        return {"states": states, "ledger": ledger, "status": status, "error": err,
                "seconds": time.perf_counter() - t0}
