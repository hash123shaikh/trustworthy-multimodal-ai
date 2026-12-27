"""Types shared by every module. Modules communicate only through these."""
from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal


class Modality(StrEnum):
    IMAGE = "image"
    TEXT = "text"
    GENOMIC = "genomic"
    CLINICAL = "clinical"


MODALITIES: tuple[Modality, ...] = tuple(Modality)


def sample_key(patient_id: str) -> str:
    """Opaque join key. This is NOT anonymisation: anyone with the ID list can recompute it."""
    return hashlib.sha256(f"tmai:{patient_id}".encode()).hexdigest()[:16]


@dataclass(frozen=True)
class AuditInfo:
    """Evaluation-only facts. Must never reach a model."""
    cohort: str
    stratum: str
    scanner: str | None = None


@dataclass(frozen=True)
class PatientSample:
    key: str
    inputs: Mapping[Modality, Any]  # an absent modality is absent, never zero-filled
    label: int | None
    audit: AuditInfo


@dataclass(frozen=True)
class Prediction:
    probs: tuple[float, ...]
    epistemic: float
    conformal_set: frozenset[int]
    present: frozenset[Modality]
    model_run_id: str


class EvidenceKind(StrEnum):
    PATIENT_FACT = "patient_fact"
    LITERATURE = "literature"
    SIMILAR_CASE = "similar_case"


@dataclass(frozen=True)
class SourceRef:
    """Where evidence came from: a PMID and character span, or a file and field."""
    origin: str
    locator: str
    sha256: str


@dataclass(frozen=True)
class Evidence:
    kind: EvidenceKind
    content: str
    source: SourceRef
    meta: Mapping[str, Any] = field(default_factory=dict, compare=False)

    @property
    def id(self) -> str:
        raw = "\x1f".join([self.kind, self.source.origin, self.source.locator, self.content])
        prefix = {"patient_fact": "P", "literature": "L", "similar_case": "S"}[self.kind]
        return prefix + hashlib.sha256(raw.encode()).hexdigest()[:10]


@dataclass(frozen=True)
class ScoredEvidence:
    evidence: Evidence
    score: float


class ClaimType(StrEnum):
    OBSERVATION = "observation"
    KNOWLEDGE = "knowledge"
    PREDICTION = "prediction"


@dataclass(frozen=True)
class Claim:
    text: str
    type: ClaimType
    cites: tuple[str, ...]


@dataclass(frozen=True)
class Verdict:
    status: Literal["supported", "contradicted", "insufficient"]
    reason: str
    score: float | None = None


@dataclass(frozen=True)
class Decision:
    action: Literal["answer", "partial", "abstain"]
    reasons: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.action != "answer" and not self.reasons:
            raise ValueError(f"action '{self.action}' needs at least one reason")
