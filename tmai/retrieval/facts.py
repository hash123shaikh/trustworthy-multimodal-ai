"""Patient facts as evidence, and what the literature says about each fact."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

import numpy as np

from tmai.data.readings import Reading
from tmai.retrieval.corpus import sha
from tmai.types import Evidence, EvidenceKind, SourceRef

_SMOKE = {0: "never smoked", 1: "former smoker", 2: "current smoker"}


def patient_facts(key: str, clinical: Mapping[str, float], reading: Reading | None = None) -> list[Evidence]:
    def fact(origin: str, name: str, value: str, phrase: str) -> Evidence:
        text = f"{name}: {value}"
        return Evidence(EvidenceKind.PATIENT_FACT, text, SourceRef(origin, f"{key}/{name}", sha(text)),
                        {"field": name, "value": value, "phrase": phrase})
    out, ok = [], {k: v for k, v in clinical.items() if v is not None and np.isfinite(v)}
    tab = "clinical_harmonized.csv"
    if "age" in ok:
        a = int(ok["age"])
        out.append(fact(tab, "Age", f"{a} years", "age over 70 years" if a >= 70 else "age under 60 years" if a < 60 else "age 60 to 70 years"))
    if "sex" in ok:
        s = "male" if ok["sex"] else "female"
        out.append(fact(tab, "Sex", s, f"{s} sex"))
    if "t" in ok:
        out.append(fact(tab, "T stage", f"T{int(ok['t'])}", f"tumour stage T{int(ok['t'])}"))
    if "n" in ok:
        out.append(fact(tab, "N stage", f"N{int(ok['n'])}", "no lymph node metastasis" if ok["n"] == 0 else "lymph node metastasis"))
    if "smoking" in ok:
        v = _SMOKE[int(ok["smoking"])]
        out.append(fact(tab, "Smoking", v, v))
    for f in reading.findings if reading else ():
        out.append(fact("AIM reading", f.field, ", ".join(f.values), f"{f.field.lower()} {', '.join(f.values)}"))
    return out


HYPOTHESES = {
    "histology": ("{} is more common in squamous cell carcinoma than in adenocarcinoma of the lung.",
                  "{} is more common in adenocarcinoma than in squamous cell carcinoma of the lung."),
    "egfr": ("{} is associated with absence of EGFR mutation in lung cancer.",
             "{} is associated with presence of EGFR mutation in lung cancer."),
}
QUERY = {"histology": "{} lung adenocarcinoma versus squamous cell carcinoma CT", "egfr": "{} EGFR mutation lung cancer CT"}

Entail = Callable[[Sequence[tuple[str, str]]], np.ndarray]  # (premise, hypothesis) -> P(entailment)


class LiteratureSupport:
    """Margin in [-1, 1] per finding: does retrieved text favour class 1 or class 0? Cached, label-free."""

    def __init__(self, index, entail: Entail, task: str, k: int = 8):
        self.index, self.entail, self.task, self.k, self.cache = index, entail, task, k, {}

    def finding(self, phrase: str) -> dict:
        if phrase not in self.cache:
            hits = [h.evidence for h in self.index.search(QUERY[self.task].format(phrase), self.k)]
            text = phrase[0].upper() + phrase[1:]
            h0, h1 = (h.format(text) for h in HYPOTHESES[self.task])
            if hits:
                p = np.asarray(self.entail([(e.content, h) for h in (h0, h1) for e in hits])).reshape(2, -1)
                d = p[1] - p[0]
                top = np.sort(np.abs(d))[::-1][:3]
                margin = float(d[np.argsort(-np.abs(d), kind="stable")[:3]].mean())
                best = [hits[i] for i in np.argsort(-np.abs(d), kind="stable")[:2]]
            else:
                margin, top, best = 0.0, np.zeros(1), []
            self.cache[phrase] = {"margin": margin, "strength": float(top.max()), "passages": best}
        return self.cache[phrase]

    def patient_margin(self, facts: Sequence[Evidence], predicted: int) -> float:
        """Mean support for the predicted class over the patient's facts; NaN if there are none."""
        m = [self.finding(f.meta["phrase"])["margin"] for f in facts]
        return float(np.mean(m)) * (1 if predicted == 1 else -1) if m else float("nan")

    def bundle(self, facts: Sequence[Evidence], n: int = 4) -> list[Evidence]:
        """The most informative passages for these facts, without looking at the prediction."""
        out: dict[str, Evidence] = {}
        for f in sorted(facts, key=lambda f: -self.finding(f.meta["phrase"])["strength"]):
            for p in self.finding(f.meta["phrase"])["passages"][:1]:
                out.setdefault(p.id, p)
        return list(out.values())[:n]
