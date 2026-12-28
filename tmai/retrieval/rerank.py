"""Second look at the best candidates: a cross-encoder reads the question and each passage together."""
from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

from tmai.types import ScoredEvidence

Score = Callable[[Sequence[tuple[str, str]]], np.ndarray]


class Reranked:
    """Same interface as LiteratureIndex: search `pool` articles, then keep the `k` the scorer likes best."""

    def __init__(self, index, score: Score, pool: int = 50):
        self.index, self.score, self.pool = index, score, pool

    def search(self, query: str, k: int = 8, **kw) -> list[ScoredEvidence]:
        hits = self.index.search(query, self.pool, **kw)
        if not hits:
            return []
        s = np.asarray(self.score([(query, h.evidence.content) for h in hits]), float)
        return [ScoredEvidence(hits[i].evidence, float(s[i])) for i in np.argsort(-s, kind="stable")[:k]]


class MedCPTCrossEncoder:
    def __init__(self, device: str = "cuda"):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        name = "ncbi/MedCPT-Cross-Encoder"
        self.torch, self.tok = torch, AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForSequenceClassification.from_pretrained(name, dtype=torch.float16).to(device).eval()

    def __call__(self, pairs: Sequence[tuple[str, str]], batch: int = 64) -> np.ndarray:
        out = []
        with self.torch.no_grad():
            for i in range(0, len(pairs), batch):
                t = self.tok([list(p) for p in pairs[i:i + batch]], truncation=True, padding=True, max_length=512, return_tensors="pt").to(self.model.device)
                out.append(self.model(**t).logits[:, 0].float().cpu().numpy())
        return np.concatenate(out)
