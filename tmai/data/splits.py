"""Patient-level repeated folds: train / calibration / test."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

from tmai.data.cohort import Cohort


@dataclass(frozen=True)
class Fold:
    repeat: int
    fold: int
    train: frozenset[str]
    calib: frozenset[str]
    test: frozenset[str]


def _rank(key: str, *salt: object) -> str:
    return hashlib.sha256(":".join(map(str, (*salt, key))).encode()).hexdigest()


def make_splits(cohort: Cohort, seed: int, n_folds: int = 5, n_repeats: int = 5,
                calib_fraction: float = 0.2) -> list[Fold]:
    """Stratified by cohort x label. Ordering comes from hashes, so row order is irrelevant."""
    dev = cohort.role("dev")
    groups = [sorted(g.key) for _, g in dev.groupby(["cohort", "label"], sort=True)]
    out = []
    for r in range(n_repeats):
        where: dict[str, int] = {}
        offset = 0
        for g in groups:
            for i, k in enumerate(sorted(g, key=lambda k: _rank(k, seed, r))):
                where[k] = (i + offset) % n_folds
            offset += len(g)
        for f in range(n_folds):
            test, calib, train = set(), set(), set()
            for g in groups:
                rest = sorted((k for k in g if where[k] != f), key=lambda k: _rank(k, seed, r, f, "calib"))
                n = max(1, int(np.floor(calib_fraction * len(rest) + 0.5)))
                test |= {k for k in g if where[k] == f}
                calib |= set(rest[:n])
                train |= set(rest[n:])
            out.append(Fold(r, f, frozenset(train), frozenset(calib), frozenset(test)))
    return out
