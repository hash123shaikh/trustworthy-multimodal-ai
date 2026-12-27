"""Metrics. A quantity that cannot be estimated is NaN, never a misleading number."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

NAN = float("nan")


def auroc(y, p) -> float:
    return float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else NAN


def auprc(y, p) -> float:
    return float(average_precision_score(y, p)) if len(np.unique(y)) == 2 else NAN


def brier(y, p) -> float:
    return float(np.mean((np.asarray(p, float) - np.asarray(y, float)) ** 2)) if len(y) else NAN


def ece(y, p, bins: int = 10, adaptive: bool = False) -> float:
    """Calibration error of P(class 1). Adaptive bins hold equal numbers of patients."""
    y, p = np.asarray(y, float), np.asarray(p, float)
    if not len(y):
        return NAN
    if adaptive:
        groups = [g for g in np.array_split(np.argsort(p, kind="stable"), bins) if len(g)]
    else:
        b = np.minimum((p * bins).astype(int), bins - 1)
        groups = [np.flatnonzero(b == i) for i in np.unique(b)]
    return float(sum(len(g) / len(y) * abs(y[g].mean() - p[g].mean()) for g in groups))


def _untie(error: np.ndarray, score: np.ndarray) -> np.ndarray:
    """Errors in order of increasing score. Tied patients share their mean error (random tie-breaking, in expectation)."""
    order = np.argsort(score, kind="stable")
    e, s = error[order].astype(float), score[order]
    _, start, n = np.unique(s, return_index=True, return_counts=True)
    return np.repeat(np.add.reduceat(e, start) / n, n)


def risk_coverage(error, score) -> tuple[np.ndarray, np.ndarray]:
    """`score` = estimated risk; patients with the lowest score are answered first."""
    e = _untie(np.asarray(error), np.asarray(score, float))
    k = np.arange(1, len(e) + 1)
    return k / len(e), np.cumsum(e) / k


def aurc(error, score) -> float:
    return float(risk_coverage(error, score)[1].mean()) if len(error) else NAN


def ca_aurc(error, score, y) -> float:
    """Class-averaged AURC: AURC inside each true class, then the mean over classes."""
    error, score, y = map(np.asarray, (error, score, y))
    return float(np.mean([aurc(error[y == c], score[y == c]) for c in np.unique(y)])) if len(y) else NAN


def risk_at_coverage(error, score, coverage: float = 0.8) -> float:
    if not len(error):
        return NAN
    c, r = risk_coverage(error, score)
    return float(r[max(1, round(coverage * len(c))) - 1])


def stratum_gap(error, score, rare, coverage: float = 0.8) -> dict[str, float]:
    """One global threshold; risk and coverage in the rare and common groups."""
    error, score, rare = np.asarray(error, float), np.asarray(score, float), np.asarray(rare, bool)
    if not len(error):
        return dict.fromkeys(("risk_rare", "risk_common", "gap", "coverage_rare", "coverage_common"), NAN)
    n = max(1, round(coverage * len(error)))
    cut = np.sort(score)[n - 1]
    below, tied = score < cut, score == cut
    w = below + tied * (n - below.sum()) / tied.sum()  # tied patients are accepted fractionally

    def one(g):
        a = w[g].sum()
        return (float((w[g] * error[g]).sum() / a) if a > 0 else NAN), (float(a / g.sum()) if g.any() else NAN)
    (rr, cr), (rc, cc) = one(rare), one(~rare)
    return {"risk_rare": rr, "risk_common": rc, "gap": rr - rc, "coverage_rare": cr, "coverage_common": cc}


def recall_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    return len(set(ranked[:k]) & relevant) / len(relevant) if relevant else NAN


def ndcg_at_k(ranked: Sequence[str], gain: dict[str, float], k: int) -> float:
    def dcg(g):
        return sum(x / np.log2(i + 2) for i, x in enumerate(g))
    best = dcg(sorted(gain.values(), reverse=True)[:k])
    return float(dcg([gain.get(d, 0.0) for d in ranked[:k]]) / best) if best > 0 else NAN
