"""Fold-fitted features: everything here sees training patients only."""
from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

import numpy as np
import pandas as pd
import torch
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from tmai.data.cohort import Cohort
from tmai.data.expression import ExpressionTransform
from tmai.types import Modality

COMPONENTS = {Modality.IMAGE: 32, Modality.TEXT: 16, Modality.GENOMIC: 16}


@dataclass
class RawFeatures:
    """Unfitted inputs, one frame per modality indexed by key. A missing row is a missing modality."""
    frames: dict[Modality, pd.DataFrame]

    @classmethod
    def build(cls, cohort: Cohort, image: pd.DataFrame | None = None, text: pd.DataFrame | None = None,
              genomic: pd.DataFrame | None = None) -> "RawFeatures":
        keys = cohort.table.key
        frames = {Modality.CLINICAL: cohort.table.set_index("key")[list(cohort.features)].astype(float)}
        for m, df in ((Modality.IMAGE, image), (Modality.TEXT, text), (Modality.GENOMIC, genomic)):
            if df is not None:
                frames[m] = df.loc[df.index.intersection(keys)]
        return cls(frames)

    def presence(self, keys: Collection[str]) -> pd.DataFrame:
        k = list(keys)
        return pd.DataFrame({m.value: pd.Index(k).isin(f.index) for m, f in self.frames.items()}, index=k)

    def pattern(self, keys: Collection[str]) -> pd.Series:
        p = self.presence(keys)
        return p.apply(lambda r: "+".join(sorted(c for c in p.columns if r[c])), axis=1)


class FoldFeatures:
    """Fit scaling, imputation, gene choice and PCA on training patients; transform anyone."""

    def __init__(self, raw: RawFeatures, train: Collection[str], seed: int = 0):
        self.vectors: dict[Modality, pd.DataFrame] = {}
        for m, df in raw.frames.items():
            tr = df.loc[df.index.isin(set(train))]
            if len(tr) < 5:
                continue
            if m is Modality.GENOMIC:
                t = ExpressionTransform().fit(tr)
                df, tr = t.transform(df), t.transform(tr)
            if m is Modality.CLINICAL:
                pipe = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler())
            else:
                n = min(COMPONENTS[m], len(tr) - 1, tr.shape[1])
                pipe = make_pipeline(StandardScaler(), PCA(n, random_state=seed), StandardScaler())
            pipe.fit(tr.to_numpy(np.float64))
            self.vectors[m] = pd.DataFrame(pipe.transform(df.to_numpy(np.float64)), index=df.index).clip(-6, 6)

    @property
    def dims(self) -> dict[Modality, int]:
        return {m: v.shape[1] for m, v in self.vectors.items()}

    def sources(self) -> dict[Modality, dict[str, torch.Tensor]]:
        return {m: dict(zip(v.index, torch.tensor(v.to_numpy(np.float32)))) for m, v in self.vectors.items()}


def balance_weights(cohort: pd.Series, label: pd.Series) -> np.ndarray:
    """P(cohort) P(label) / P(cohort, label): under these weights the cohort says nothing about the label."""
    df = pd.DataFrame({"c": np.asarray(cohort), "y": np.asarray(label, int)})
    n = len(df)
    joint = df.groupby(["c", "y"]).c.transform("size")
    w = (df.groupby("c").c.transform("size") * df.groupby("y").y.transform("size") / n / joint).to_numpy(float)
    return w / w.mean()
