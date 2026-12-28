"""Check every claim against its citations, outside the generator."""
from __future__ import annotations

import re
from collections.abc import Callable, Sequence

import numpy as np

from tmai.types import Claim, ClaimType, Evidence, EvidenceKind, Verdict

Nli = Callable[[Sequence[tuple[str, str]]], np.ndarray]  # -> (n, 3): entailment, neutral, contradiction
# Words a claim may add to its source. Everything else must come from the source, so extra content is caught.
_NEUTRAL = set("""is are was has have with in of at and which that it this s shows showing seen located found region area patient patients tumor
tumour nodule lesion mass old aged year years stage reading described classified as include includes including on to""".split())
_PREDICTION_WORDS = set("""model predicts predicted prediction predicting class is as with of at and calibrated probability has assigns assigned
to for this patient tumor tumour case lesion percent it""".split())
_POLARITY = {"absent", "none", "no", "not", "without", "absence"}
_GENERIC = _POLARITY | {"present", "normal", "yes"}
_CLASS = re.compile(r"adenocarcinoma|squamous|EGFR|mutant|mutation|wild[- ]type|cancer type|histolog", re.I)
_NEG = re.compile(r"\b(no|not|without|absent|absence|none|never|lacks?)\b", re.I)
_OVERCLAIM = re.compile(r"\b(certain(ly)?|definite(ly)?|proven|proves?|confirm(s|ed)?|correct|guarantee[sd]?)\b", re.I)


def _numbers(s: str) -> list[float]:
    return [float(x) for x in re.findall(r"(?<![A-Za-z\d.])\d+(?:\.\d+)?", s)]


def _norm(s: str) -> str:
    words = re.sub(r"[^a-z0-9]+", " ", s.lower()).split()
    return " ".join(w for w in words if w not in ("the", "a", "an"))


def _words(s: str) -> set[str]:
    """Words without numbers (checked separately). Codes such as T2 stay; a plural counts as its singular."""
    return {w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in _norm(s).split() if not w.isdigit()}


def _word_in(needle: str, hay: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])", hay) is not None


_NEUTRAL, _PREDICTION_WORDS = (_words(" ".join(x)) for x in (_NEUTRAL, _PREDICTION_WORDS))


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
        extra = _words(claim.text) - _words(predicted) - _PREDICTION_WORDS
        if extra:
            return Verdict("insufficient", "says more than the model run does")
        return Verdict("supported", "matches the model run")

    @staticmethod
    def _observation(claim: Claim, cited: list[Evidence]) -> Verdict:
        if any(e.kind is not EvidenceKind.PATIENT_FACT for e in cited):
            return Verdict("insufficient", "an observation must cite patient facts")
        if _CLASS.search(claim.text):
            return Verdict("insufficient", "an observation may not state a diagnosis")
        text, words = _norm(claim.text), _words(claim.text)
        source = " ".join(e.content for e in cited)
        negated = False
        for e in cited:
            field, values = str(e.meta["field"]), [_norm(v) for v in str(e.meta["value"]).split(",")]
            negative = any(set(v.split()) & _POLARITY for v in values)
            negated |= negative
            stated = [_word_in(v, text) or (v in _POLARITY and bool(words & _POLARITY)) for v in values if v]
            if not all(stated):
                return Verdict("contradicted", f"value of '{field}' is not stated exactly")
            if any(set(v.split()) <= _GENERIC for v in values) and not _words(field) - _NEUTRAL <= words:
                return Verdict("insufficient", f"'{field}' is not named")  # "present" means nothing without its finding
        if any(n not in _numbers(source) for n in _numbers(claim.text)):
            return Verdict("contradicted", "contains a number that is not in the source")
        if words & _POLARITY and not negated:
            return Verdict("contradicted", "negates the source")
        if words & _POLARITY and len(cited) > 1:
            return Verdict("insufficient", "mixes a negative finding with others")  # unclear what is negated
        if words - _words(source) - _NEUTRAL - (_POLARITY if negated else set()):
            return Verdict("insufficient", "says more than the source does")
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


LEVELS = ("supported", "partially supported", "contradicted", "unsupported", "not verifiable")
_PARTS = re.compile(r"(?<=[a-z0-9)%])[.;]\s+|,?\s+(?:whereas|while|in addition)\s*,?\s+", re.I)


def grade(nli: Nli, text: str, cited: Sequence[Evidence], threshold: float = 0.5) -> str:
    """Five-level label for a literature claim. Every part of the claim is checked on its own, so one true half cannot carry a false one."""
    if not cited or any(e.kind is not EvidenceKind.LITERATURE for e in cited) or re.search(r"\b(this|the) patient\b", text, re.I):
        return "not verifiable"
    parts = [p.strip(" .,;") for p in _PARTS.split(text) if len(p.split()) >= 3] or [text]
    p = np.asarray(nli([(e.content, c) for c in parts for e in cited])).reshape(len(parts), len(cited), 3).max(1)
    yes = p[:, 0] >= threshold
    if ((p[:, 2] >= threshold) & (p[:, 2] > p[:, 0])).any():
        return "contradicted"
    return "supported" if yes.all() else "partially supported" if yes.any() else "unsupported"
