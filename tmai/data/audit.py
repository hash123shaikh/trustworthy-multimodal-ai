"""Leakage checks: split overlap, shortcut association, duplicate scans."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

from tmai.data.cohort import CLINICAL_FEATURES, Cohort
from tmai.data.splits import Fold

FORBIDDEN = {"patient_id", "dataset", "site", "ct_date", "stage_type", "treatment", "os_days", "os_event",
             "kras", "alk", "recurrence", "rfs_days", "adjuvant_chemo", "adjuvant_radiation"}


@dataclass(frozen=True)
class AuditReport:
    problems: tuple[str, ...]
    presence_vs_label: pd.DataFrame | None = None

    @property
    def ok(self) -> bool:
        return not self.problems


def audit(cohort: Cohort, folds: list[Fold], presence: pd.DataFrame | None = None) -> AuditReport:
    """`presence`: bool frame indexed by key, one column per modality."""
    bad = [f"forbidden feature: {c}" for c in FORBIDDEN & set(CLINICAL_FEATURES[cohort.task])]
    dev = set(cohort.role("dev").key)
    for f in folds:
        tag = f"repeat {f.repeat} fold {f.fold}"
        if f.train & f.test or f.train & f.calib or f.calib & f.test:
            bad.append(f"{tag}: patient in more than one set")
        if (f.train | f.calib | f.test) != dev:
            bad.append(f"{tag}: sets do not equal the development cohort")
    for r in {f.repeat for f in folds}:
        n = pd.Series([k for f in folds if f.repeat == r for k in f.test]).value_counts()
        if len(n) != len(dev) or (n != 1).any():
            bad.append(f"repeat {r}: patients not tested exactly once")
    table = None
    if presence is not None:
        d = cohort.role("dev").set_index("key")
        rows = [{"modality": m, "cohort": c, "present": int(p.sum()), "patients": len(p),
                 "positive_rate_if_present": float(y[p].mean()) if p.any() else np.nan,
                 "positive_rate_if_absent": float(y[~p].mean()) if (~p).any() else np.nan}
                for m in presence for c, y, p in
                [("all dev", d.label.astype(float), presence.loc[d.index, m])] +
                [(c, g.label.astype(float), presence.loc[g.index, m]) for c, g in d.groupby("cohort")]]
        table = pd.DataFrame(rows)
    return AuditReport(tuple(bad), table)


def thumbnail(x: torch.Tensor, size: int = 32) -> np.ndarray:
    t = F.adaptive_avg_pool3d(x.float().reshape(1, 1, *x.shape[-3:]), size).flatten().numpy()
    t = t - t.mean()
    return t / (np.linalg.norm(t) + 1e-8)


def find_near_duplicates(keys: list[str], thumbs: np.ndarray, threshold: float = 0.98) -> list[tuple[str, str, float]]:
    """Finds the same scan, not the same person scanned twice."""
    c = thumbs @ thumbs.T
    i, j = np.where(np.triu(c, 1) >= threshold)
    return sorted(((keys[a], keys[b], float(c[a, b])) for a, b in zip(i, j)), key=lambda p: -p[2])
