"""Masked attention over modality tokens."""
from __future__ import annotations

from collections.abc import Mapping

import torch
from torch import nn

from tmai.data.dataset import Batch, ModalityDropout
from tmai.types import MODALITIES, Modality


class AttentionFusion(nn.Module):
    def __init__(self, dims: Mapping[Modality, int], width: int = 32, heads: int = 4, dropout: float = 0.3):
        super().__init__()
        self.proj = nn.ModuleDict({m.value: nn.Sequential(nn.Linear(d, width), nn.LayerNorm(width), nn.GELU(),
                                                          nn.Dropout(dropout)) for m, d in dims.items()})
        self.kind = nn.Parameter(torch.randn(len(MODALITIES), width) * 0.02)
        self.query = nn.Parameter(torch.randn(1, 1, width) * 0.02)
        self.attn = nn.MultiheadAttention(width, heads, dropout=0.1, batch_first=True)
        self.head = nn.Sequential(nn.LayerNorm(width), nn.Dropout(dropout), nn.Linear(width, 1))

    def forward(self, batch: Batch) -> tuple[torch.Tensor, torch.Tensor]:
        """Logits (B,) and attention weights (B, 4). Absent modalities get exactly zero weight."""
        tokens, present = [], batch.present.clone()
        for i, m in enumerate(MODALITIES):
            if m.value in self.proj and m in batch.inputs:
                x = torch.where(batch.present[:, [i]], batch.inputs[m], 0.0)  # NaN never reaches a weight
                tokens.append(self.proj[m.value](x) + self.kind[i])
            else:
                present[:, i] = False
                tokens.append(self.kind[i].expand(len(batch.present), -1))
        if not present.any(1).all():
            raise ValueError("a patient has no usable modality")
        t = torch.stack(tokens, 1)
        out, w = self.attn(self.query.expand(len(t), -1, -1), t, t, key_padding_mask=~present)
        return self.head(out[:, 0]).squeeze(-1), w[:, 0]


def train_fusion(batch: Batch, dims: Mapping[Modality, int], weight: torch.Tensor, seed: int, epochs: int = 150,
                 lr: float = 2e-3, weight_decay: float = 0.05, modality_dropout: float = 0.3, kind: type = AttentionFusion) -> nn.Module:
    """Full-batch training for a fixed number of steps. No early stopping, so no data are spent or peeked at."""
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(seed)
        model = kind(dims)
        opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
        drop = ModalityDropout(modality_dropout, seed)
        model.train()
        for _ in range(epochs):
            seen = drop(batch)
            z, _ = model(seen)
            loss = (nn.functional.binary_cross_entropy_with_logits(z, batch.label.float(), reduction="none") * weight).mean()
            if hasattr(model, "extra_loss"):
                loss = loss + model.extra_loss(seen)
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
    return model.eval()


@torch.no_grad()
def ensemble_logits(models: list[nn.Module], batch: Batch) -> torch.Tensor:
    return torch.stack([m(batch)[0] for m in models])


@torch.no_grad()
def dropout_logits(models: list[nn.Module], batch: Batch, passes: int = 10, seed: int = 0) -> torch.Tensor:
    """Monte Carlo dropout: repeated passes with dropout left on. Returns (models, passes, patients)."""
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(seed)
        out = torch.stack([torch.stack([m.train()(batch)[0] for _ in range(passes)]) for m in models])
    for m in models:
        m.eval()
    return out
