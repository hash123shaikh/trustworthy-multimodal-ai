"""Check every claim against its citations, outside the generator."""
from __future__ import annotations

import re
from collections.abc import Callable, Sequence

import numpy as np

from tmai.types import Claim, ClaimType, Evidence, EvidenceKind, Verdict

Nli = Callable[[Sequence[tuple[str, str]]], np.ndarray]  # -> (n, 3): entailment, neutral, contradiction
_CLASS = re.compile(r"adenocarcinoma|squamous|EGFR|mutant|mutation|wild[- ]type|cancer type|histolog", re.I)
_NEG = re.compile(r"\b(no|not|without|absent|absence|none|never|lacks?)\b", re.I)
_OVERCLAIM = re.compile(r"\b(certain(ly)?|definite(ly)?|proven|proves?|confirm(s|ed)?|correct|guarantee[sd]?)\b", re.I)


def _numbers(s: str) -> list[float]:
    return [float(x) for x in re.findall(r"(?<![A-Za-z\d.])\d+(?:\.\d+)?", s)]


def _norm(s: str) -> str:
    words = re.sub(r"[^a-z0-9]+", " ", s.lower()).split()
    return " ".join(w for w in words if w not in ("the", "a", "an"))


def _word_in(needle: str, hay: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])", hay) is not None


class Verifier:
    def __init__(self, nli: Nli, threshold: float = 0.5):
        self.nli, self.threshold = nli, threshold

    def check(self, claim: Claim, evidence: Sequence[Evidence], predicted: str, prob: float, model_run_id: str) -> Verdict:
        if not claim.cites:
            return Verdict("insufficient", "no citation")
        known = {e.id: e for e in evidence}
        if claim.type is ClaimType.PREDICTION:
            return self._prediction(claim, predicted, prob, model_run_id)
        if any(c not in known for c in claim.cites):
            return Verdict("insufficient", "cites a source that was not provided")
        cited = [known[c] for c in claim.cites]
        if claim.type is ClaimType.OBSERVATION:
            return self._observation(claim, cited)
        return self._knowledge(claim, cited)

    @staticmethod
    def _prediction(claim: Claim, predicted: str, prob: float, run: str) -> Verdict:
        if claim.cites != (run,):
            return Verdict("insufficient", "a prediction claim must cite the model run only")
        if _norm(predicted) not in _norm(claim.text):
            return Verdict("contradicted", "names a different class")
        if _NEG.search(claim.text) or _OVERCLAIM.search(claim.text):
            return Verdict("contradicted", "negates or overstates the prediction")
        nums = _numbers(claim.text)
        if not nums or any(min(abs(n - prob), abs(n - 100 * prob) / 100) > 0.0051 for n in nums):
            return Verdict("contradicted", "probability missing or different")
        return Verdict("supported", "matches the model run")

    @staticmethod
    def _observation(claim: Claim, cited: list[Evidence]) -> Verdict:
        if any(e.kind is not EvidenceKind.PATIENT_FACT for e in cited):
            return Verdict("insufficient", "an observation must cite patient facts")
        if _CLASS.search(claim.text):
            return Verdict("insufficient", "an observation may not state a diagnosis")
        text, source = _norm(claim.text), " ".join(e.content for e in cited)
        for e in cited:
            values = [_norm(v) for v in str(e.meta["value"]).split(",")]
            if not all(_word_in(v, text) for v in values if v):
                return Verdict("contradicted", f"value of '{e.meta['field']}' is not stated exactly")
        if any(n not in _numbers(source) for n in _numbers(claim.text)):
            return Verdict("contradicted", "contains a number that is not in the source")
        if _NEG.search(claim.text) and not _NEG.search(source):
            return Verdict("contradicted", "negates the source")
        return Verdict("supported", "exact match")

    def _knowledge(self, claim: Claim, cited: list[Evidence]) -> Verdict:
        if any(e.kind is not EvidenceKind.LITERATURE for e in cited):
            return Verdict("insufficient", "a knowledge claim must cite literature")
        if re.search(r"\b(this|the) patient\b", claim.text, re.I):
            return Verdict("insufficient", "literature says nothing about this patient")
        p = np.asarray(self.nli([(e.content, claim.text) for e in cited]))
        ent, con = float(p[:, 0].max()), float(p[:, 2].max())
        if con >= self.threshold and con > ent:
            return Verdict("contradicted", "the source contradicts the claim", ent)
        if ent >= self.threshold:
            return Verdict("supported", "entailed by the source (automatic check)", ent)
        return Verdict("insufficient", "the source does not clearly say this", ent)
