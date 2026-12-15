"""Model training (protocol v1.0 §5): stratified 70/30 split per seed, RF and XGB, no tuning."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, average_precision_score, roc_auc_score
from sklearn.model_selection import train_test_split

from .encoding import Encoder


def split(df: pd.DataFrame, seed: int, test_size: float = 0.30):
    tr, te = train_test_split(df.index.to_numpy(), test_size=test_size, stratify=df["y"], random_state=seed)
    return np.sort(tr), np.sort(te)


def make_classifier(name: str, cfg: dict, seed: int):
    c = dict(cfg[name])
    if name == "rf":
        return RandomForestClassifier(n_estimators=c["n_estimators"], min_samples_leaf=c["min_samples_leaf"],
                                      random_state=seed, n_jobs=c.get("n_jobs", 1))
    if name == "xgb":
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=c["n_estimators"], max_depth=c["max_depth"], eval_metric=c["eval_metric"],
                             random_state=seed, n_jobs=c.get("n_jobs", 1))
    raise ValueError(name)


def set_single_thread(model):
    """Prediction-time only: identical outputs, lets workers run in parallel."""
    if hasattr(model, "n_jobs"):
        try:
            model.set_params(n_jobs=1)
        except Exception:  # pragma: no cover
            model.n_jobs = 1
    return model


@dataclass
class Fitted:
    clf: str
    encoding: str
    seed: int
    encoder: Encoder
    model: object

    def proba(self, X_can: pd.DataFrame, na_rule: str = "child") -> np.ndarray:
        return self.model.predict_proba(self.encoder.transform(X_can, na_rule).to_numpy(float))[:, 1]


def fit(clf: str, encoding: str, seed: int, train: pd.DataFrame, features, children, cfg: dict) -> Fitted:
    enc = Encoder(encoding, features, children).fit(train[features])
    m = make_classifier(clf, cfg, seed)
    m.fit(enc.transform(train[features]).to_numpy(float), train["y"].to_numpy(int))
    return Fitted(clf, encoding, seed, enc, m)


def metrics(f: Fitted, test: pd.DataFrame, features) -> dict:
    p = f.proba(test[features])
    y = test["y"].to_numpy(int)
    return {"auroc": roc_auc_score(y, p), "auprc": average_precision_score(y, p),
            "accuracy": accuracy_score(y, (p >= 0.5).astype(int)), "prevalence_test": float(y.mean()),
            "n_test": int(len(y)), "n_pred_pos": int((p >= 0.5).sum())}
