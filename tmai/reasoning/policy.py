"""Turn signals into answer / partial / abstain, always with reasons."""
from __future__ import annotations

from tmai.types import Decision


def decide(risk: float, threshold: float, conformal_set: frozenset[int], predicted: int,
           literature_margin: float, supported_fraction: float, parse_failed: bool) -> Decision:
    """`threshold` is chosen on calibration patients. Model confidence alone never forces an answer."""
    why = []
    if risk > threshold:
        why.append("estimated risk of error is above the threshold")
    if len(conformal_set) != 1:
        why.append("both classes remain plausible" if conformal_set else "the case is unlike the calibration patients")
    elif predicted not in conformal_set:
        why.append("the conformal set excludes the predicted class")
    if why:
        return Decision("abstain", tuple(why))
    soft = []
    if parse_failed or supported_fraction < 0.5:
        soft.append("few explanation claims are supported by a source")
    if literature_margin == literature_margin and literature_margin < 0:
        soft.append("retrieved literature leans against the prediction")
    return Decision("partial", tuple(soft)) if soft else Decision("answer", ())
