"""Free clinical notes: type, sections, dates, negation and timing, with every item tied to its place in the original text.

No cohort of this study has free notes, so this is tested on invented notes only. The identifier search finds common patterns.
It is not a certified de-identification tool: a person must check real notes before they leave the hospital.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

_TYPES = (("pathology report", r"patholog|histolog|specimen|biopsy"), ("radiology report", r"\bCT\b|radiolog|\bMRI\b|PET|impression"),
          ("treatment summary", r"radiotherapy|chemotherapy|\bGy\b|treatment summary"), ("follow-up note", r"follow[- ]?up|surveillance|clinic visit"))
_SECTION = re.compile(r"^[ \t]*(history|clinical history|indication|technique|findings|impression|diagnosis|assessment|plan|follow[- ]?up|treatment|medications?)[ \t]*:", re.I | re.M)
_MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b|\b(\d{1,2}) (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* (\d{4})\b", re.I)  # 03/04/2020 is ambiguous, so it is masked, not read
_IDENTIFIERS = re.compile(r"(?i:\b(?:mrn|patient id|hospital no|record no)\b[.:# ]*)(?P<a>[\w-]*\d[\w-]*)|\b(?:Dr|Mr|Mrs|Ms|Prof)\.? (?P<b>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?)"
                          r"|(?i:patient name|name)[ \t]*:[ \t]*(?P<c>[^\n,;]+)|(?P<d>[\w.+-]+@[\w-]+\.[\w.]+)|(?P<e>\+?\d[\d ()-]{8,}\d)|(?P<f>\b\d{1,2}/\d{1,2}/\d{2,4}\b)")
_NEGATED = re.compile(r"\b(no|not|without|denies|negative for|free of|absence of|no evidence of|ruled out)\b", re.I)
_POSSIBLE = re.compile(r"\b(possible|possibly|probable|suspected|suspicious for|may|might|cannot exclude|cannot be excluded|questionable)\b", re.I)
_PAST = re.compile(r"\b(history of|previous|previously|prior|past)\b", re.I)
_BREAK = re.compile(r"\b(but|however|although|except)\b|;", re.I)
CONCEPTS = {"recurrence": r"recurren\w+|relapse\w*", "metastasis": r"metasta\w+", "adenocarcinoma": r"adenocarcinoma\w*", "squamous cell carcinoma": r"squamous(?: cell)? carcinoma\w*",
            "EGFR mutation": r"EGFR[- ]mutat\w+", "emphysema": r"emphysema\w*", "pleural effusion": r"pleural effusions?"}
_VARIABLES = {"t_stage": r"\bc?p?T([0-4])[a-c]?(?=N|\b)", "n_stage": r"N([0-3])[a-c]?(?=M|\b)", "dose_gy": r"\b(\d+(?:\.\d+)?) ?Gy\b"}


@dataclass(frozen=True)
class Mention:
    concept: str
    status: str      # present, negated, possible or past
    start: int       # place in the original text
    end: int
    sentence: str


@dataclass(frozen=True)
class Section:
    name: str
    start: int
    end: int


@dataclass(frozen=True)
class Note:
    source: str      # the identifier of the document
    kind: str
    text: str        # identifiers masked with characters of the same number, so places do not move
    sha256: str      # of the original text
    sections: tuple[Section, ...]
    mentions: tuple[Mention, ...]
    variables: dict[str, float]
    days: tuple[int, ...]  # dates, counted from the reference date


def mask_identifiers(text: str) -> str:
    out = list(text)
    for m in _IDENTIFIERS.finditer(text):
        a, b = next(m.span(g) for g in m.groupdict() if m[g] is not None)
        out[a:b] = "_" * (b - a)
    return "".join(out)


def _sections(text: str) -> tuple[Section, ...]:
    m = list(_SECTION.finditer(text))
    if not m:
        return (Section("text", 0, len(text)),)
    first = [Section("text", 0, m[0].start())] if text[:m[0].start()].strip() else []
    return tuple(first + [Section(a[1].lower(), a.start(), b) for a, b in zip(m, [*(x.start() for x in m[1:]), len(text)])])


def _status(before: str, after: str) -> str:
    """Only words of the same clause count. Negation wins over doubt, doubt over timing."""
    before, after = _BREAK.split(before)[-1] or "", _BREAK.split(after)[0]
    if _NEGATED.search(before) or re.match(r"[\w ]{0,20}\b(is|was|were|are)? ?(not (seen|present|identified)|ruled out|absent)\b", after, re.I):
        return "negated"
    if _POSSIBLE.search(before) or re.match(r"[\w ]{0,20}\b(cannot be excluded|is possible|is suspected)\b", after, re.I):
        return "possible"
    return "past" if _PAST.search(before) else "present"


def find_mentions(text: str) -> tuple[Mention, ...]:
    out = []
    for s in re.finditer(r"[^.\n]+(?:\.(?=\d)[^.\n]+)*", text):
        for name, pattern in CONCEPTS.items():
            for m in re.finditer(rf"\b(?:{pattern})", s[0], re.I):
                out.append(Mention(name, _status(s[0][:m.start()], s[0][m.end():]), s.start() + m.start(), s.start() + m.end(), s[0].strip()))
    return tuple(sorted(out, key=lambda m: m.start))


def read_note(source: str, text: str, reference: date) -> Note:
    """`reference`: usually the day of diagnosis. Dates become days before or after it, and are masked in the text."""
    days, clean = [], text  # dates first: the phone pattern would swallow them
    for m in _DATE.finditer(clean):
        y, mo, d = (int(m[1]), int(m[2]), int(m[3])) if m[1] else (int(m[6]), _MONTHS[m[5][:3].lower()], int(m[4]))
        try:
            days.append((date(y, mo, d) - reference).days)
        except ValueError:
            pass
        clean = clean[:m.start()] + "_" * (m.end() - m.start()) + clean[m.end():]
    clean = mask_identifiers(clean)
    kind = max(_TYPES, key=lambda t: len(re.findall(t[1], text, re.I)))
    found = {n: float(m[1]) for n, p in _VARIABLES.items() if (m := re.search(p, clean))}
    return Note(source, kind[0] if re.search(kind[1], text, re.I) else "other", clean, hashlib.sha256(text.encode()).hexdigest(), _sections(clean), find_mentions(clean), found, tuple(days))


def drop_duplicates(notes: Sequence[Note]) -> list[Note]:
    """The first copy is kept. Case and spacing do not count."""
    seen: dict[str, Note] = {}
    for n in notes:
        seen.setdefault(" ".join(n.text.lower().split()), n)
    return list(seen.values())


def embed_sections(notes: Sequence[Note], encoder: Callable[[Sequence[str]], np.ndarray]) -> pd.DataFrame:
    """One row per section, with its document, place and checksum. The status of each finding is added as words, because vectors alone blur it."""
    rows, texts = [], []
    for n in notes:
        for s in n.sections:
            said = "; ".join(f"{m.concept}: {m.status}" for m in n.mentions if s.start <= m.start < s.end)
            rows.append({"source": n.source, "kind": n.kind, "section": s.name, "start": s.start, "end": s.end, "sha256": n.sha256})
            texts.append(n.text[s.start:s.end].strip() + (f" [{said}]" if said else ""))
    return pd.DataFrame(rows).assign(vector=list(encoder(texts)))


def patient_vector(sections: pd.DataFrame, query: np.ndarray | None = None) -> np.ndarray:
    """Attention over sections: closer to `query` counts more. Without a query, the mean."""
    v = np.stack(sections.vector.to_list())
    if query is None:
        return v.mean(0)
    s = v @ query / (np.linalg.norm(v, axis=1) * np.linalg.norm(query) + 1e-9)
    w = np.exp((s - s.max()) / 0.1)
    return (w / w.sum()) @ v
