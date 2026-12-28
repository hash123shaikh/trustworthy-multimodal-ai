"""Patient-level bootstrap. Fitted models are held fixed."""
from __future__ import annotations

from collections.abc import Callable

import numpy as np


def bootstrap_ci(stat: Callable[[np.ndarray], float], n: int, draws: int = 2000, seed: int = 0,
                 level: float = 0.95) -> dict[str, float]:
    """`stat` maps patient indices to a number. For a paired difference, compute both sides on the same indices."""
    rng = np.random.default_rng(seed)
    est = float(stat(np.arange(n))) if n else float("nan")
    v = np.array([stat(rng.integers(0, n, n)) for _ in range(draws)], float) if n else np.array([])
    ok = v[np.isfinite(v)]
    if not np.isfinite(est) or len(ok) < 0.9 * draws:
        return {"estimate": est, "low": float("nan"), "high": float("nan"), "n": n}
    a = (1 - level) / 2
    lo, hi = np.quantile(ok, [a, 1 - a])
    return {"estimate": est, "low": float(lo), "high": float(hi), "n": n}


def mcnemar(wrong_a, wrong_b) -> dict[str, float]:
    """Exact test: do two models make a different number of errors on the same patients?"""
    from scipy.stats import binomtest
    a, b = np.asarray(wrong_a, bool), np.asarray(wrong_b, bool)
    only_a, only_b = int((a & ~b).sum()), int((~a & b).sum())
    p = binomtest(only_a, only_a + only_b).pvalue if only_a + only_b else 1.0
    return {"only_a_wrong": only_a, "only_b_wrong": only_b, "p": float(p)}


def delong(y, p_a, p_b) -> dict[str, float]:
    """DeLong test for two correlated AUROCs."""
    from scipy.stats import norm
    y = np.asarray(y, int)
    parts = []
    for p in (np.asarray(p_a, float), np.asarray(p_b, float)):
        pos, neg = p[y == 1], p[y == 0]
        s = (pos[:, None] > neg) + 0.5 * (pos[:, None] == neg)
        parts.append((s.mean(), s.mean(1), s.mean(0)))
    (a, a1, a0), (b, b1, b0) = parts
    var = np.var(a1 - b1, ddof=1) / len(a1) + np.var(a0 - b0, ddof=1) / len(a0)
    p = 2 * norm.sf(abs(a - b) / np.sqrt(var)) if var > 0 else 1.0
    return {"auroc_a": float(a), "auroc_b": float(b), "difference": float(a - b), "p": float(p)}
