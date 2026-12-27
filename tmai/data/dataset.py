"""Assemble samples and batch them when modalities are missing."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

import torch
from torch.utils.data import Dataset

from tmai.data.cohort import Cohort
from tmai.types import MODALITIES, AuditInfo, Modality, PatientSample

Source = Mapping[str, torch.Tensor]  # key -> 1D feature vector; a missing key means a missing modality


class MultimodalDataset(Dataset):
    def __init__(self, cohort: Cohort, keys: Sequence[str], sources: Mapping[Modality, Source]):
        self.rows = cohort.table.set_index("key").loc[list(keys)]
        self.sources = dict(sources)

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int) -> PatientSample:
        r, key = self.rows.iloc[i], self.rows.index[i]
        inputs = {m: s[key] for m, s in self.sources.items() if key in s}
        if not inputs:
            raise ValueError(f"sample {key} has no modality at all")
        label = None if r.isna()["label"] else int(r.label)
        return PatientSample(key, inputs, label, AuditInfo(r.cohort, r.stratum))


@dataclass
class Batch:
    inputs: dict[Modality, torch.Tensor]  # (B, D); rows of absent modalities are NaN
    present: torch.Tensor                 # (B, 4) bool, in MODALITIES order
    label: torch.Tensor                   # -1 when unknown


def collate(samples: Sequence[PatientSample]) -> Batch:
    present = torch.tensor([[m in s.inputs for m in MODALITIES] for s in samples])
    inputs = {}
    for m in MODALITIES:
        have = [s.inputs[m] for s in samples if m in s.inputs]
        if have:
            blank = torch.full_like(have[0], float("nan"))
            inputs[m] = torch.stack([s.inputs.get(m, blank) for s in samples])
    return Batch(inputs, present, torch.tensor([-1 if s.label is None else s.label for s in samples]))


class ModalityDropout:
    """Hide modalities at random during training, always keeping at least one."""

    def __init__(self, p: float, seed: int):
        self.p, self.gen = p, torch.Generator().manual_seed(seed)

    def __call__(self, batch: Batch) -> Batch:
        keep = batch.present & (torch.rand(batch.present.shape, generator=self.gen) >= self.p)
        score = torch.rand(batch.present.shape, generator=self.gen).masked_fill(~batch.present, -1)
        rescue = torch.zeros_like(keep).scatter_(1, score.argmax(1, keepdim=True), True)
        keep = torch.where(keep.any(1, keepdim=True), keep, rescue)
        inputs = {m: torch.where(keep[:, [MODALITIES.index(m)]], x, torch.nan) for m, x in batch.inputs.items()}
        return replace(batch, inputs=inputs, present=keep)
