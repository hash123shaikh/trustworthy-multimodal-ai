"""Hybrid search: BM25 + dense vectors, joined by reciprocal rank."""
from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Callable, Sequence

import numpy as np

from tmai.types import Evidence, EvidenceKind, ScoredEvidence

Embed = Callable[[Sequence[str]], np.ndarray]


def tokens(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


class LiteratureIndex:
    """Accepts only published literature with a PMID, so generated text can never become evidence."""

    def __init__(self, passages: Sequence[Evidence], embed_query: Embed | None = None, vectors: np.ndarray | None = None):
        import faiss
        from rank_bm25 import BM25Okapi
        for p in passages:
            if p.kind is not EvidenceKind.LITERATURE or not re.fullmatch(r"PMID:\d+", p.source.origin):
                raise ValueError(f"not published literature: {p.source.origin}")
        self.passages = list(passages)
        self.bm25 = BM25Okapi([tokens(p.meta.get("title", "") + " " + p.content) for p in passages])
        self.embed_query, self.faiss = embed_query, None
        if vectors is not None:
            if len(vectors) != len(passages):
                raise ValueError("one vector per passage is required")
            self.faiss = faiss.IndexFlatIP(vectors.shape[1])  # exact search; MedCPT uses inner product
            self.faiss.add(np.ascontiguousarray(vectors, np.float32))

    def search(self, query: str, k: int = 8, pool: int = 50, mode: str = "hybrid", per_article: int = 1) -> list[ScoredEvidence]:
        lists = []
        if mode in ("hybrid", "bm25"):
            s = self.bm25.get_scores(tokens(query))
            lists.append([i for i in np.argsort(-s, kind="stable")[:pool] if s[i] > 0])
        if mode in ("hybrid", "dense") and self.faiss is not None:
            lists.append([i for i in self.faiss.search(self.embed_query([query]).astype(np.float32), pool)[1][0] if i >= 0])
        fused: dict[int, float] = defaultdict(float)
        for ranked in lists:
            for r, i in enumerate(ranked):
                fused[int(i)] += 1 / (60 + r)
        out, seen = [], defaultdict(int)
        for i in sorted(fused, key=lambda i: (-fused[i], i)):
            p = self.passages[i]
            if seen[p.source.origin] < per_article:
                seen[p.source.origin] += 1
                out.append(ScoredEvidence(p, fused[i]))
            if len(out) == k:
                break
        return out


class MedCPT:
    """Dense encoders. Query and article sides are separate models."""

    def __init__(self, side: str, device: str = "cuda"):
        import torch
        from transformers import AutoModel, AutoTokenizer
        name = f"ncbi/MedCPT-{side.capitalize()}-Encoder"
        self.tok, self.torch = AutoTokenizer.from_pretrained(name), torch
        self.model = AutoModel.from_pretrained(name).to(device).eval()
        self.max_len = 64 if side == "query" else 512

    def __call__(self, texts: Sequence, batch: int = 32) -> np.ndarray:
        out = []
        with self.torch.no_grad():
            for i in range(0, len(texts), batch):
                t = self.tok(list(texts[i:i + batch]), truncation=True, padding=True, max_length=self.max_len,
                             return_tensors="pt").to(self.model.device)
                out.append(self.model(**t).last_hidden_state[:, 0].float().cpu().numpy())
        return np.concatenate(out)
