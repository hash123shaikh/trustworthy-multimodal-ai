"""Generate, parse (one retry), verify, and keep only supported claims."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass

from tmai.reasoning.prompt import SYSTEM, ParseError, Prompt, parse_claims
from tmai.reasoning.verifier import Verifier
from tmai.types import Claim, ClaimType, Verdict

Generate = Callable[..., list[str]]


@dataclass(frozen=True)
class Explanation:
    kept: tuple[Claim, ...]
    removed: tuple[tuple[Claim, Verdict], ...]
    raw: str                      # model output, stored apart from evidence
    parse_failed: bool = False

    @property
    def supported_fraction(self) -> float:
        """Prediction claims are excluded: repeating the model is not support."""
        k = sum(c.type is not ClaimType.PREDICTION for c in self.kept)
        r = sum(c.type is not ClaimType.PREDICTION for c, _ in self.removed)
        return k / (k + r) if k + r else 0.0

    def to_json(self) -> dict:
        return {"kept": [asdict(c) for c in self.kept], "raw": self.raw, "parse_failed": self.parse_failed,
                "removed": [{"claim": asdict(c), "verdict": asdict(v)} for c, v in self.removed],
                "supported_fraction": self.supported_fraction}


def verify_all(claims: Sequence[Claim], prompt: Prompt, verifier: Verifier, raw: str) -> Explanation:
    kept, removed = [], []
    for c in claims:
        v = verifier.check(c, list(prompt.alias.values()), *prompt.prediction, prompt.model_run_id)
        kept.append(c) if v.status == "supported" else removed.append((c, v))
    return Explanation(tuple(kept), tuple(removed), raw)


def explain(prompts: Sequence[Prompt], generate: Generate, verifier: Verifier, images: Sequence | None = None) -> list[Explanation]:
    raw = generate(SYSTEM, [p.user for p in prompts], images)
    out = []
    for i, (p, r) in enumerate(zip(prompts, raw)):
        for attempt in range(2):
            try:
                out.append(verify_all(parse_claims(r, p), p, verifier, r))
                break
            except ParseError:
                if attempt:
                    out.append(Explanation((), (), r, parse_failed=True))
                else:
                    r = generate(SYSTEM, [p.user + "\nReturn valid JSON only, exactly in the requested format."],
                                 [images[i]] if images is not None else None)[0]
    return out
