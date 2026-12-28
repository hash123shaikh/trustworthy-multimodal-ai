"""PubMed abstracts as citable passages. Queries hold disease concepts only, never patient data."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from tmai.types import Evidence, EvidenceKind, SourceRef

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
_LUNG = '(lung neoplasms[mh] OR "non-small cell lung cancer"[tiab] OR "lung cancer"[tiab])'
_PAIR = '(adenocarcinoma[tiab] AND "squamous cell"[tiab])'
QUERIES = {
    "ct_histology": f"{_LUNG} AND {_PAIR} AND (CT[tiab] OR tomography[tiab])",
    "ct_signs": f"{_LUNG} AND (adenocarcinoma[tiab] OR squamous[tiab]) AND CT[tiab] AND (cavit*[tiab] OR spicul*[tiab] OR "
                "\"ground-glass\"[tiab] OR lobulat*[tiab] OR \"air bronchogram\"[tiab] OR \"pleural retraction\"[tiab] OR necrosis[tiab])",
    "location": f"{_LUNG} AND {_PAIR} AND (central[tiab] OR peripheral[tiab] OR lobe[tiab])",
    "emphysema": f"{_LUNG} AND {_PAIR} AND (emphysema[tiab] OR COPD[tiab] OR fibrosis[tiab])",
    "epidemiology": f"{_LUNG} AND {_PAIR} AND (smoking[ti] OR sex[ti] OR women[ti] OR gender[ti] OR age[ti] OR stage[ti])",
    "egfr_ct": f"{_LUNG} AND EGFR[ti] AND mutation*[tiab] AND CT[tiab]",
    "egfr_clinical": f"{_LUNG} AND EGFR[ti] AND mutation*[ti] AND (smok*[tiab] OR women[tiab] OR female[tiab]) AND prevalence[tiab]",
}
# Papers that report on the same public patients would let a label leak back in as "evidence".
SAME_PATIENTS = re.compile(r"NSCLC[- ]Radio(mics|genomics)|\bTCIA\b|Cancer Imaging Archive|\bLUNG[ -]?1\b|MAASTRO|"
                           r"GSE103584|GSE58661|R01 cohort|radiogenomics data ?set", re.I)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _get(endpoint: str, **params) -> bytes:
    data = urllib.parse.urlencode({"db": "pubmed", "tool": "tmai", **params}).encode()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(EUTILS + endpoint, data=data, timeout=40) as r:
                return r.read()
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))
    raise AssertionError


def parse_pubmed(xml: bytes) -> list[dict]:
    out = []
    for a in ET.fromstring(xml).iter("PubmedArticle"):
        c = a.find("MedlineCitation")
        parts = [((p.get("Label") + ": ") if p.get("Label") else "") + "".join(p.itertext()).strip()
                 for p in c.findall("Article/Abstract/AbstractText")]
        text = re.sub(r"\s+", " ", " ".join(parts)).strip()
        kinds = {t.text for t in c.findall("Article/PublicationTypeList/PublicationType")}
        if len(text) < 200 or "Retracted Publication" in kinds:
            continue
        year = c.findtext("Article/Journal/JournalIssue/PubDate/Year") or \
            (c.findtext("Article/Journal/JournalIssue/PubDate/MedlineDate") or "")[:4]
        out.append({"pmid": c.findtext("PMID"), "title": "".join(c.find("Article/ArticleTitle").itertext()).strip(),
                    "journal": c.findtext("Article/Journal/ISOAbbreviation") or "", "year": year, "abstract": text,
                    "same_patients": bool(SAME_PATIENTS.search(text) or SAME_PATIENTS.search("".join(c.find("Article/ArticleTitle").itertext())))})
    return out


def download(path: Path, per_query: int = 400) -> dict:
    """Write one JSON object per abstract. Abstracts stay on this machine; publishers may hold copyright."""
    articles, counts = {}, {}
    for name, q in QUERIES.items():
        ids = json.loads(_get("esearch.fcgi", term=f"({q}) AND english[la] AND hasabstract", retmode="json",
                              retmax=per_query, sort="relevance"))["esearchresult"]["idlist"]
        counts[name] = len(ids)
        new = [i for i in ids if i not in articles]
        for s in range(0, len(new), 200):
            time.sleep(0.4)
            for a in parse_pubmed(_get("efetch.fcgi", id=",".join(new[s:s + 200]), retmode="xml")):
                articles[a["pmid"]] = a | {"query": name, "retrieved": time.strftime("%F"), "sha256": sha(a["abstract"])}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(articles[k]) + "\n" for k in sorted(articles, key=int)))
    return {"queries": counts, "articles": len(articles), "excluded_same_patients": sum(a["same_patients"] for a in articles.values())}


def split_passages(text: str, sentences: int = 3, stride: int = 2) -> list[tuple[int, int]]:
    """Character spans of overlapping sentence windows. Text is never rewritten."""
    ends = [m.end() for m in re.finditer(r"(?<=[a-z0-9)%])[.?!](?=\s+[A-Z])", text)] + [len(text)]
    starts = [0] + [e + 1 for e in ends[:-1]]
    spans = [(starts[i], ends[min(i + sentences, len(ends)) - 1]) for i in range(0, len(ends), stride)]
    keep = [s for i, s in enumerate(spans) if i == 0 or s[1] > spans[i - 1][1]]
    return keep


_LABEL = re.compile(r"(?:^|(?<=\s))[A-Z][A-Z/&,\- ]{3,40}: ")


def split_sections(text: str) -> list[tuple[int, int]]:
    """One span per labelled part of the abstract (METHODS: ..., RESULTS: ...); the whole abstract if it has no labels."""
    starts = sorted({0, *(m.start() for m in _LABEL.finditer(text))})
    spans = [(a, len(text[:b].rstrip())) for a, b in zip(starts, [*starts[1:], len(text)])]
    return [s for s in spans if s[1] > s[0]]


SPLITS = {"1 sentence": lambda t: split_passages(t, 1, 1), "3 sentences": split_passages, "5 sentences": lambda t: split_passages(t, 5, 3),
          "sections": split_sections, "whole abstract": lambda t: [(0, len(t))]}


def load_passages(path: Path, split=split_passages) -> list[Evidence]:
    out = []
    for line in Path(path).read_text().splitlines():
        a = json.loads(line)
        if sha(a["abstract"]) != a["sha256"]:
            raise ValueError(f"abstract {a['pmid']} changed after download")
        if a["same_patients"]:
            continue
        for s, e in split(a["abstract"]):
            out.append(Evidence(EvidenceKind.LITERATURE, a["abstract"][s:e],
                                SourceRef(f"PMID:{a['pmid']}", f"abstract:{s}-{e}", a["sha256"]),
                                {"title": a["title"], "journal": a["journal"], "year": a["year"]}))
    return out
