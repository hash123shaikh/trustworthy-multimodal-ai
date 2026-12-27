"""Similar training patients. Labels are visible only for the fold's training patients."""
from __future__ import annotations

from collections.abc import Collection

import numpy as np
import pandas as pd

from tmai.models.tabular import FoldFeatures
from tmai.types import Modality


class CaseIndex:
    """Cosine similarity on CT and clinical vectors, the two modalities every patient has."""

    def __init__(self, ff: FoldFeatures, labels: pd.Series, train: Collection[str]):
        parts = [ff.vectors[m] / np.sqrt(ff.vectors[m].shape[1]) for m in (Modality.IMAGE, Modality.CLINICAL) if m in ff.vectors]
        x = pd.concat(parts, axis=1, join="inner")
        self.x = x.div(np.linalg.norm(x, axis=1) + 1e-9, axis=0)
        self.train = self.x.loc[self.x.index.isin(set(train))]
        self.labels = labels.loc[self.train.index].astype(int)

    def search(self, key: str, k: int = 10) -> pd.DataFrame:
        s = self.train.drop(index=key, errors="ignore") @ self.x.loc[key]
        top = s.sort_values(ascending=False, kind="stable").head(k)
        return pd.DataFrame({"similarity": top, "label": self.labels.loc[top.index]})

    def agreement(self, key: str, predicted: int, k: int = 10) -> float:
        return float((self.search(key, k).label == predicted).mean())
