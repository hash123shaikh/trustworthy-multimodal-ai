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
