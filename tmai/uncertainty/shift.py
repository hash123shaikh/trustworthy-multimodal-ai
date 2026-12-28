"""How far is a patient from the training patients?"""
from __future__ import annotations

from collections.abc import Collection, Mapping

import numpy as np
import pandas as pd


class TrainingDistance:
    """Mahalanobis distance per data type (shrunken covariance), averaged over the types a patient has."""

    def __init__(self, vectors: Mapping, train: Collection[str]):
        from sklearn.covariance import LedoitWolf
        self.vectors = vectors
        self.models = {m: LedoitWolf().fit(v.loc[v.index.isin(set(train))].to_numpy()) for m, v in vectors.items()}

    def score(self, keys: Collection[str]) -> pd.Series:
        parts = {}
        for m, v in self.vectors.items():
            x = v.loc[v.index.isin(set(keys))]
            if len(x):
                parts[str(m)] = pd.Series(np.sqrt(self.models[m].mahalanobis(x.to_numpy()) / x.shape[1]), index=x.index)
        return pd.DataFrame(parts).reindex(list(keys)).mean(axis=1)
