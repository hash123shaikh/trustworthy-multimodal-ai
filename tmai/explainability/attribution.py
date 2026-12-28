"""What drove a prediction: exact Shapley values and class activation maps."""
from __future__ import annotations

from collections.abc import Callable, Hashable, Sequence
from itertools import combinations
from math import factorial

import numpy as np
import torch


def shapley(players: Sequence[Hashable], value: Callable[[frozenset], np.ndarray]) -> dict:
    """Exact Shapley values. `value` gives the model output when only these players are known. They add up to value(all) - value(none)."""
    n = len(players)
    v = {frozenset(c): np.asarray(value(frozenset(c)), float) for k in range(n + 1) for c in combinations(players, k)}
    out = {}
    for p in players:
        rest = [q for q in players if q != p]
        out[p] = sum(factorial(k) * factorial(n - k - 1) / factorial(n) * (v[frozenset(c) | {p}] - v[frozenset(c)])
                     for k in range(n) for c in combinations(rest, k))
    return out


def class_map(maps: torch.Tensor, weight: torch.Tensor, toward: int) -> torch.Tensor:
    """Grad-CAM for a mean-pooled network with a linear last layer, where the gradient of the output is the weight itself.
    `maps`: (channels, ...). Keeps only what speaks for class `toward` (0 or 1)."""
    s = torch.tensordot(weight.to(maps), maps, dims=1) * (1 if toward == 1 else -1)
    return s.clamp(min=0)


def map_agreement(cam: torch.Tensor, tumour: torch.Tensor) -> dict[str, float]:
    """Share of the map on the tumour, the share expected by chance, and whether the strongest point touches it.
    `tumour`: share of each cell that is tumour, same shape as the map."""
    if float(cam.sum()) <= 0 or float(tumour.sum()) <= 0:
        return {"on_tumour": float("nan"), "by_chance": float("nan"), "peak_hit": float("nan"), "peak_by_chance": float("nan")}
    return {"on_tumour": float((cam * tumour).sum() / cam.sum()), "by_chance": float(tumour.mean()),
            "peak_hit": float(tumour.flatten()[cam.argmax()] > 0), "peak_by_chance": float((tumour > 0).float().mean())}
