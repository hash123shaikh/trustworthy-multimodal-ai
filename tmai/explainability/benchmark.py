"""Claims whose right answer is known, because the errors were added on purpose to sentences of real abstracts."""
from __future__ import annotations

import re
from collections.abc import Sequence

import numpy as np

from tmai.types import Evidence

_FLIP = {"higher": "lower", "lower": "higher", "increased": "decreased", "decreased": "increased", "more": "less", "less": "more",
         "larger": "smaller", "smaller": "larger", "positive": "negative", "negative": "positive"}
_WORD = re.compile(rf"\b({'|'.join(_FLIP)})\b(?!\s+than\s+\d)", re.I)


def flip(sentence: str) -> str | None:
    """Turn the first comparison round: 'higher' becomes 'lower'. None if the sentence has no comparison."""
    out, n = _WORD.subn(lambda m: _FLIP[m[0].lower()], sentence, count=1)
    return out if n else None


def sentences(passage: Evidence) -> list[str]:
    parts = re.split(r"(?<=[a-z0-9)%])[.?!]\s+(?=[A-Z])", passage.content)
    return [re.sub(r"^[A-Z][A-Z/&, -]{3,40}: ", "", p).strip(" .") for p in parts]


def build(passages: Sequence[Evidence], n: int, seed: int) -> list[dict]:
    """`n` claims per level. Each: claim, cited passages, and the true level."""
    rng, pool = np.random.default_rng(seed), []
    for i in rng.permutation(len(passages)):
        s = [x for x in sentences(passages[i]) if 60 <= len(x) <= 220 and flip(x) and re.search(r"adenocarcinoma|squamous|EGFR|tumou?r|nodul|cancer|carcinoma", x, re.I)
             and not re.search(r"[;]|whereas|while|in addition|\bpatient\b", x, re.I)]
        if s and passages[i].source.origin not in {p.source.origin for p, _ in pool}:
            pool.append((passages[i], s[0]))
        if len(pool) == 6 * n:
            break
    if len(pool) < 6 * n:
        raise ValueError("not enough usable sentences")
    a = [pool[k * n:(k + 1) * n] for k in range(6)]
    low = [x[0].lower() + x[1:] if x[1:2].islower() else x for _, x in a[5]]
    return ([{"claim": s, "cited": [p], "truth": "supported"} for p, s in a[0]]
            + [{"claim": f"{s}; {other}", "cited": [p], "truth": "partially supported"} for (p, s), other in zip(a[1], low)]
            + [{"claim": flip(s), "cited": [p], "truth": "contradicted"} for p, s in a[2]]
            + [{"claim": s, "cited": [p]} | {"truth": "unsupported"} for (_, s), (p, _) in zip(a[3], a[4])]
            + [{"claim": s, "cited": [], "truth": "not verifiable"} if j % 2 else {"claim": f"In this patient, {s}", "cited": [p], "truth": "not verifiable"}
               for j, (p, s) in enumerate(a[4])])
