"""Late fusion baseline: mean logit of the available single-modality logistic models."""
from __future__ import annotations

import numpy as np
import pandas as pd

from tmai.models.baselines import fit_logistic
from tmai.models.tabular import FoldFeatures


def late_fusion(ff: FoldFeatures, table: pd.DataFrame, train, keys, balanced: bool = True) -> pd.Series:
    z = {}
    for m, v in ff.vectors.items():
        tr = v.loc[v.index.isin(set(train))]
        if table.loc[tr.index].label.nunique() < 2:
            continue
        te = v.loc[v.index.isin(set(keys))]
        if len(te):
            z[m] = pd.Series(fit_logistic(tr, table, balanced).decision_function(te.to_numpy()), index=te.index)
    logit = pd.DataFrame(z).reindex(list(keys)).mean(axis=1)
    return 1 / (1 + np.exp(-logit))
