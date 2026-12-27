"""Change the literature evidence and see whether the explanation changes with it."""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import replace

import numpy as np

from tmai.types import Evidence

_SWAP = {"adenocarcinoma": "squamous cell carcinoma", "squamous cell carcinoma": "adenocarcinoma",
         "adenocarcinomas": "squamous cell carcinomas", "squamous cell carcinomas": "adenocarcinomas"}
_PATTERN = re.compile("|".join(sorted(_SWAP, key=len, reverse=True)), re.I)


def remove(lit: Sequence[Evidence]) -> list[Evidence]:
    return []


def swap(lit: Sequence[Evidence], pool: Sequence[Evidence], seed: int) -> list[Evidence]:
    """Unrelated passages from other articles."""
    used = {e.source.origin for e in lit}
    other = [e for e in pool if e.source.origin not in used]
    return [other[i] for i in np.random.default_rng(seed).choice(len(other), len(lit), replace=False)]


def contradict(lit: Sequence[Evidence]) -> list[Evidence]:
    """Exchange the two diagnoses in the text. Test material only: marked, and refused by the literature index."""
    out = []
    for e in lit:
        text = _PATTERN.sub(lambda m: _SWAP[m[0].lower()], e.content)
        out.append(replace(e, content=text, source=replace(e.source, origin="COUNTERFACTUAL:" + e.source.origin)))
    return out
