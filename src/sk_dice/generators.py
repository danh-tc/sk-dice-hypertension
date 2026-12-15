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
- sk_dice       : dice_random_m + constructor map T (00 §6.3): every raw candidate x~ from the DiCE sampler is
                  replaced by T(x~) before the ledger; returned CFs are T(x~). sk_dice_k1 / sk_dice_k12 = ablations.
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

GENERATORS = ("dice_random", "dice_genetic", "dice_random_m", "dice_filter")  # G2 set (default of g2_generate)
SK_GENERATORS = ("sk_dice", "sk_dice_k1", "sk_dice_k12")                         # G4: knowledge map T
SENSITIVITY_GENERATORS = ("dice_genetic_patched",)                                # G5: mutation uniform(lo, hi)
ALL_GENERATORS = GENERATORS + SK_GENERATORS + SENSITIVITY_GENERATORS
MATCHED = ("dice_random_m", "dice_filter") + SK_GENERATORS
SK_RULES = {"sk_dice": ("K1", "K2", "K3"), "sk_dice_k1": ("K1",), "sk_dice_k12": ("K1", "K2")}
SAMPLE_SIZE = 100


class LedgerModel:
    """sklearn-style classifier for DiCE. predict_proba goes through the current ledger."""

    _estimator_type = "classifier"

    def __init__(self, features):
        self.features = list(features)
        self.classes_ = np.array([0, 1])
        self.ledger: BudgetLedger | None = None
        self.setup_mode = False
        self.transform = None  # sk_dice: callable raw canonical rows -> T(rows)

    def _X(self, X) -> np.ndarray:
        if isinstance(X, pd.DataFrame):
            X = X[self.features]
        return np.atleast_2d(np.asarray(X, dtype=float))

    def predict_proba(self, X):
        X = self._X(X)
        if self.transform is not None and not self.setup_mode:
            X = self.transform(X)
        p = self.ledger.setup(X) if self.setup_mode else self.ledger.evaluate(X)
        return np.column_stack([1.0 - p, p])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class DiceRunner:
    """One per (fitted model, generator). Builds the DiCE explainer once; `run` per query."""

    def __init__(self, fitted, space: Space, train: pd.DataFrame, generator: str, cap: int, total_cfs: int = 4):
        import dice_ml
        if generator not in ALL_GENERATORS:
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
        method = "genetic" if generator.startswith("dice_genetic") else "random"
        self.explainer = dice_ml.Dice(data, model, method=method)
        self.setup_rows_model = 0
        if method == "genetic":
            self._patch_kdtree()
        if generator == "dice_genetic_patched":
            self._patch_mutation()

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

    def _patch_mutation(self):
        """Sensitivity only (00 §6): DiCE 0.12 mutates continuous genes with uniform(lo, lo) (PR #472).
        Patched: uniform(lo, hi), rounded to the feature's decimal precision (as DiCE's own random init does),
        so mutated states stay on the canonical grid. Everything else is the released mate()."""
        ex = self.explainer
        di = ex.data_interface
        prec = di.get_decimal_precisions()

        def mate(k1, k2, features_to_vary, query_instance):
            one_init = np.zeros(di.number_of_features)
            for j in range(di.number_of_features):
                gp1, gp2 = k1[j], k2[j]
                feat_name = di.feature_names[j]
                prob = random.random()
                if prob < 0.40:
                    one_init[j] = gp1
                elif prob < 0.80:
                    one_init[j] = gp2
                else:
                    if feat_name in features_to_vary:
                        if feat_name in di.continuous_feature_names:
                            lo, hi = ex.feature_range[feat_name][0], ex.feature_range[feat_name][1]
                            one_init[j] = np.round(np.random.uniform(lo, hi), prec[j])
                        else:
                            one_init[j] = np.random.choice(ex.feature_range[feat_name])
                    else:
                        one_init[j] = query_instance[j]
            return one_init

        ex.mate = mate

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
        if not self.generator.startswith("dice_genetic"):
            kw.update(sample_size=SAMPLE_SIZE, random_seed=int(rng_seed))
        if self.generator in MATCHED:
            kw["posthoc_sparsity_param"] = None
        kmap = None
        if self.generator in SK_GENERATORS:
            kmap = KnowledgeMap(self.space, SK_RULES[self.generator], rng_seed)
        self.wrapper.transform = kmap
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
                if kmap is not None:  # DiCE returns raw x~; the evaluated (and returned) CF is T(x~)
                    states = kmap(states)
        except GeneratorStalled as e:
            status, err = "stalled_after_cap", str(e)[:200]
        except Exception as e:
            if "No counterfactuals found" in str(e):  # DiCE's normal no-CF outcome (raised by dice-ml 0.12)
                status = "ok"
            else:  # logged, counted as runtime error, output = none
                status, err = "error", f"{type(e).__name__}: {str(e)[:200]}"
        self.wrapper.transform = None
        return {"states": states, "ledger": ledger, "status": status, "error": err,
                "seconds": time.perf_counter() - t0, "kmap": kmap}


class KnowledgeMap:
    """Knowledge map T (protocol v1.0 §6.3), children processed parent -> child (recursive activation):
    1. not active            -> c = ⊥                                              (K1)
    2. active and c = ⊥       -> resample c from Q restricted to D_c ∩ range_c       (K2)
    3. active and c not in D_c -> resample likewise                                  (K3)
    otherwise keep c. Parents, root and free features are never changed. T(x) = x for x in V.
    Q for an integer canonical feature is DiCE Random's uniform integer over the train range, so the restricted
    sampler is uniform over the integers of D_c ∩ [min_train, max_train]; SMK_STATUS: uniform over {1, 2}.
    The query's own RNG stream (not DiCE's global RNG) is used; T is memoised per raw state so the same x~ always
    maps to the same T(x~) within a query.
    """

    def __init__(self, space: Space, rules=("K1", "K2", "K3"), rng_seed: int = 0):
        from .rules import DOMAINS
        from .schema import PAQ_GROUPS
        self.space, self.rules = space, set(rules)
        self.rng = np.random.default_rng([int(rng_seed), 6_3])
        self.memo: dict[bytes, np.ndarray] = {}
        self.n_changed = {"K1": 0, "K2": 0, "K3": 0}
        ix = space.idx
        order = []  # (child_idx, parent_idx or None, kind, domain)
        for p, d, m in PAQ_GROUPS.values():
            order.append((ix[d], ("eq1", ix[p]), DOMAINS["days"]))
            order.append((ix[m], ("eq1", ix[p]), DOMAINS["minutes"]))
        if "SMK_STATUS" in ix:
            order.append((ix["SMK_STATUS"], ("eq1", ix["SMQ020"]), "smk"))
            order.append((ix["SMD650"], ("smd", ix["SMK_STATUS"]), DOMAINS["SMD650"]))
        self.order = order
        self.lo_r, self.hi_r = space.lo, space.hi

    def _active(self, x, act):
        kind, j = act
        if kind == "eq1":
            return x[j] == 1
        # SMD650: active iff SMK_STATUS == 2 and SMK_STATUS itself active (SMQ020 == 1)
        return x[j] == 2 and x[self.space.idx["SMQ020"]] == 1

    def _sample(self, c, dom):
        if dom == "smk":
            return float(self.rng.choice([1.0, 2.0]))
        lo = max(int(np.ceil(self.lo_r[c])), dom[0])
        hi = min(int(np.floor(self.hi_r[c])), dom[1])
        if hi < lo:  # train range does not reach D_c: fall back to D_c (logged by n_changed)
            lo, hi = dom
        return float(self.rng.integers(lo, hi + 1))

    @staticmethod
    def _in_dom(v, dom):
        if dom == "smk":
            return v in (1.0, 2.0)
        return float(v).is_integer() and dom[0] <= v <= dom[1]

    def map_row(self, x: np.ndarray) -> np.ndarray:
        from .ledger import state_key
        k = state_key(x)
        if k in self.memo:
            return self.memo[k]
        y = np.array(x, dtype=float)
        for c, act, dom in self.order:
            a = self._active(y, act)
            if not a:
                if "K1" in self.rules and y[c] != 0:
                    y[c] = 0.0
                    self.n_changed["K1"] += 1
            elif y[c] == 0:
                if "K2" in self.rules:
                    y[c] = self._sample(c, dom)
                    self.n_changed["K2"] += 1
            elif not self._in_dom(y[c], dom):
                if "K3" in self.rules:
                    y[c] = self._sample(c, dom)
                    self.n_changed["K3"] += 1
        self.memo[k] = y
        return y

    def __call__(self, X: np.ndarray) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, dtype=float))
        return np.array([self.map_row(x) for x in X]) if len(X) else X
