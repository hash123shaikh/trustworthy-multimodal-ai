"""Selectors: estimate the chance that a prediction is wrong, from chosen signals."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

EVIDENCE = ("case_agreement", "literature_margin", "supported_fraction")
SELECTORS: dict[str, tuple[str, ...]] = {
    "confidence": ("confidence",),
    "joint": ("confidence", "disagreement", *EVIDENCE),
    "disagreement": ("disagreement",),
    "evidence": EVIDENCE,
}


class Selector:
    """Same fitting procedure for every selector, so only the inputs differ."""

    def __init__(self, signals: tuple[str, ...], c: float = 0.5):
        self.signals = list(signals)
        self.model = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                                   LogisticRegression(C=c, max_iter=2000))

    def fit(self, calib: pd.DataFrame) -> "Selector":
        err = calib.error.to_numpy(int)
        self.constant_ = float(err.mean()) if len(np.unique(err)) < 2 else None
        if self.constant_ is None:
            self.model.fit(calib[self.signals].to_numpy(float), err)
        return self

    def risk(self, df: pd.DataFrame) -> np.ndarray:
        if self.constant_ is not None:
            return np.full(len(df), self.constant_)
        return self.model.predict_proba(df[self.signals].to_numpy(float))[:, 1]
