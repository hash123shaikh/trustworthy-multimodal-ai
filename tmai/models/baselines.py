"""Logistic baselines: clinical only, single modality, hospital only, modality presence only."""
from __future__ import annotations

from collections.abc import Callable, Iterable

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from tmai.data.cohort import Cohort
from tmai.data.splits import Fold
from tmai.models.tabular import FoldFeatures, RawFeatures, balance_weights
from tmai.types import Modality

Design = Callable[[Fold], pd.DataFrame]  # fold -> numeric frame indexed by key


def design_modality(raw: RawFeatures, m: Modality) -> Design:
    return lambda fold: FoldFeatures(RawFeatures({m: raw.frames[m]}), fold.train).vectors.get(m, pd.DataFrame())


def design_hospital(cohort: Cohort) -> Design:
    d = pd.get_dummies(cohort.table.set_index("key").cohort).astype(float)
    return lambda fold: d


def design_presence(raw: RawFeatures, cohort: Cohort) -> Design:
    p = raw.presence(cohort.table.key).astype(float)
    return lambda fold: p


def fit_logistic(x: pd.DataFrame, table: pd.DataFrame, balanced: bool, c: float = 0.1) -> LogisticRegression:
    t = table.loc[x.index]
    w = balance_weights(t.cohort, t.label) if balanced else None
    return LogisticRegression(C=c, max_iter=2000).fit(x.to_numpy(), t.label.astype(int), sample_weight=w)


def out_of_fold(cohort: Cohort, folds: Iterable[Fold], design: Design, balanced: bool = False) -> pd.DataFrame:
    """Rows: repeat, fold, key, p. Patients without the modality are left out, not guessed."""
    t, rows = cohort.table.set_index("key"), []
    for f in folds:
        x = design(f)
        tr = x.loc[x.index.isin(f.train)]
        te = x.loc[x.index.isin(f.test)]
        if not len(te) or t.loc[tr.index].label.nunique() < 2:
            continue
        p = fit_logistic(tr, t, balanced).predict_proba(te.to_numpy())[:, 1]
        rows.append(pd.DataFrame({"repeat": f.repeat, "fold": f.fold, "key": te.index, "p": p}))
    return pd.concat(rows, ignore_index=True)


def patient_mean(oof: pd.DataFrame, cohort: Cohort) -> pd.DataFrame:
    """Average the repeats, one row per patient, with label and audit columns."""
    p = oof.groupby("key").p.mean()
    t = cohort.table.set_index("key").loc[p.index, ["cohort", "stratum", "label"]]
    return t.assign(p=p, label=t.label.astype(int))
