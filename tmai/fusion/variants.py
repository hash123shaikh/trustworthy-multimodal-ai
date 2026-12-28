"""Other ways to combine data types, compared with the registered attention fusion. All accept missing types."""
from __future__ import annotations

from collections.abc import Mapping

import torch
from torch import nn

from tmai.data.dataset import Batch
from tmai.fusion.attention import AttentionFusion
from tmai.types import MODALITIES, Modality


class _Tokens(nn.Module):
    """One vector per data type; an absent type is zero and marked absent."""

    def __init__(self, dims: Mapping[Modality, int], width: int = 32, dropout: float = 0.3):
        super().__init__()
        self.width = width
        self.proj = nn.ModuleDict({m.value: nn.Sequential(nn.Linear(d, width), nn.LayerNorm(width), nn.GELU(), nn.Dropout(dropout)) for m, d in dims.items()})

    def tokens(self, batch: Batch) -> tuple[torch.Tensor, torch.Tensor]:
        out, present = [], batch.present.clone()
        for i, m in enumerate(MODALITIES):
            if m.value in self.proj and m in batch.inputs:
                here = batch.present[:, [i]]
                out.append(self.proj[m.value](torch.where(here, batch.inputs[m], 0.0)) * here)
            else:
                present[:, i] = False
                out.append(torch.zeros(len(batch.present), self.width))
        if not present.any(1).all():
            raise ValueError("a patient has no usable modality")
        return torch.stack(out, 1), present

    @staticmethod
    def output(width: int, dropout: float = 0.3) -> nn.Module:
        return nn.Sequential(nn.LayerNorm(width), nn.Dropout(dropout), nn.Linear(width, 1))


class EarlyFusion(_Tokens):
    """Join all vectors end to end, then a small network."""

    def __init__(self, dims, width: int = 32):
        super().__init__(dims, width)
        self.head = nn.Sequential(nn.Linear(width * len(MODALITIES), width), nn.GELU(), self.output(width))

    def forward(self, batch):
        t, present = self.tokens(batch)
        return self.head(t.flatten(1)).squeeze(-1), present / present.sum(1, keepdim=True)


class GatedFusion(_Tokens):
    """A learned weight per data type; the weights of the types a patient has sum to 1."""

    def __init__(self, dims, width: int = 32):
        super().__init__(dims, width)
        self.gate = nn.ModuleList(nn.Linear(width, 1) for _ in MODALITIES)
        self.head = self.output(width)

    def forward(self, batch):
        t, present = self.tokens(batch)
        g = torch.cat([f(t[:, i]) for i, f in enumerate(self.gate)], 1).masked_fill(~present, -torch.inf).softmax(1)
        return self.head((g.unsqueeze(-1) * t).sum(1)).squeeze(-1), g


class CrossAttentionFusion(_Tokens):
    """Every data type looks at every other one; then the mean over the types a patient has."""

    def __init__(self, dims, width: int = 32, heads: int = 4):
        super().__init__(dims, width)
        self.kind = nn.Parameter(torch.randn(len(MODALITIES), width) * 0.02)
        self.attn = nn.MultiheadAttention(width, heads, dropout=0.1, batch_first=True)
        self.norm, self.head = nn.LayerNorm(width), self.output(width)

    def forward(self, batch):
        t, present = self.tokens(batch)
        t = t + self.kind
        a, w = self.attn(t, t, t, key_padding_mask=~present)
        weight = (present / present.sum(1, keepdim=True)).unsqueeze(-1)
        return self.head((self.norm(t + a) * weight).sum(1)).squeeze(-1), (w * weight).sum(1)


class ContrastiveFusion(GatedFusion):
    """Gated fusion that also learns to match each scan with its own patient's reading (InfoNCE)."""
    PAIR, TEMPERATURE, SHARE = (Modality.IMAGE, Modality.TEXT), 0.2, 0.2

    def extra_loss(self, batch: Batch) -> torch.Tensor:
        t, present = self.tokens(batch)
        i, j = (MODALITIES.index(m) for m in self.PAIR)
        both = present[:, i] & present[:, j]
        if both.sum() < 2:
            return torch.zeros(())
        a, b = (nn.functional.normalize(t[both, k], dim=-1) for k in (i, j))
        s, own = a @ b.T / self.TEMPERATURE, torch.arange(int(both.sum()))
        return self.SHARE * (nn.functional.cross_entropy(s, own) + nn.functional.cross_entropy(s.T, own)) / 2


FUSIONS = {"attention": AttentionFusion, "early": EarlyFusion, "gated": GatedFusion, "cross-attention": CrossAttentionFusion, "contrastive": ContrastiveFusion}
