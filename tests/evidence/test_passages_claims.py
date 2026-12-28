"""Passage lengths, reranking, search reliability and the claim benchmark. Texts are invented."""
import sys

import numpy as np
import pandas as pd
import pytest

from tmai.config import ROOT
from tmai.explainability.benchmark import build, flip
from tmai.reasoning.verifier import LEVELS, grade
from tmai.retrieval.corpus import SPLITS, sha
from tmai.retrieval.index import LiteratureIndex
from tmai.retrieval.reliability import FEATURES, Reliability, search_features, shorten
from tmai.retrieval.rerank import Reranked
from tmai.types import Evidence, EvidenceKind, SourceRef

ABSTRACT = "BACKGROUND: Lung cancer is common. We asked why. METHODS: We read 90 scans. Two people did it. RESULTS: Cavities were seen. They were rare."


def paper(i, text, year="2020"):
    return Evidence(EvidenceKind.LITERATURE, text, SourceRef(f"PMID:{i}", f"abstract:0-{len(text)}", sha(text)), {"title": "", "journal": f"J{i % 3}", "year": year})


@pytest.mark.parametrize("name", SPLITS)
def test_every_split_covers_the_text_without_changing_it(name):
    spans = SPLITS[name](ABSTRACT)
    covered = {i for a, b in spans for i in range(a, b)}
    assert all(0 <= a < b <= len(ABSTRACT) for a, b in spans) and {i for i, c in enumerate(ABSTRACT) if c != " "} <= covered


def test_sections_start_at_labels():
    assert [ABSTRACT[a:b].split(":")[0] for a, b in SPLITS["sections"](ABSTRACT)] == ["BACKGROUND", "METHODS", "RESULTS"]
    assert SPLITS["sections"]("No labels here. None.") == [(0, 21)]


def test_reranker_reorders_and_keeps_k():
    ix = LiteratureIndex([paper(i, f"lung cavity word{i}") for i in range(12)])
    r = Reranked(ix, lambda pairs: [float(p.endswith("word7")) for _, p in pairs], pool=12).search("lung cavity word3", 4)
    assert len(r) == 4 and r[0].evidence.source.origin == "PMID:7" and Reranked(ix, None).search("zzz", 4) == []


def test_search_features_and_reliability():
    p = [paper(i, f"finding{i} in lung cancer patients", str(2000 + i)) for i in range(10)]
    v = np.eye(10, dtype=np.float32)
    ix = LiteratureIndex(p, lambda q: np.stack([v[int(x.split()[0][7:])] for x in q]), v)
    f, hits = search_features(ix, v, {e.id: i for i, e in enumerate(p)}, "finding4 lung cancer scan patients", 2026)
    assert set(f) == set(FEATURES) and hits[0].source.origin == "PMID:4" and f["top_similarity"] == 1 and f["gap"] == 1 and 0 < f["journal_variety"] < 1
    assert shorten("a b c d e") == "a b c e" and shorten("a b") == "a b"
    rng = np.random.default_rng(0)
    d = pd.DataFrame(rng.normal(size=(400, len(FEATURES))), columns=FEATURES)
    q = Reliability().fit(d, d.gap > 0).predict(d)
    assert q[d.gap > 1].mean() > .9 and q[d.gap < -1].mean() < .1


def fake_nli(pairs):
    """Entailed if copied from the source, contradicted if only the comparison was turned round."""
    out = []
    for src, claim in pairs:
        s, c = src.lower(), claim.lower().strip(" .")
        back = (flip(claim) or "").lower().strip(" .")
        out.append([1, 0, 0] if c in s else [0, 0, 1] if back and back in s else [0, 1, 0])
    return np.array(out, float)


def test_benchmark_has_known_answers():
    p = [paper(i, f"The rate of adenocarcinoma was higher in group {i} than in every other group of this study. Second sentence.") for i in range(40)]
    items = build(p, 5, 0)
    assert pd.Series([x["truth"] for x in items]).value_counts().to_dict() == dict.fromkeys(LEVELS, 5)
    assert all(grade(fake_nli, x["claim"], x["cited"]) == x["truth"] for x in items)
    assert flip("Higher risk") == "lower risk" and flip("No comparison") is None


def test_ladder_uses_evidence_in_the_right_direction():
    sys.path.insert(0, str(ROOT / "experiments" / "05_abstention"))
    from ladder import add_retrieval, toward_class_1
    d = toward_class_1(pd.DataFrame({"pred": [1, 0], "case_agreement": [.9, .9], "literature_margin": [.4, np.nan]}))
    assert d.case_vote.round(6).tolist() == [.4, -.4] and d.literature_vote.tolist() == [.4, 0]
    rng, n = np.random.default_rng(0), 800
    y = rng.integers(0, 2, n)
    logit = rng.normal(size=n)
    pred = (logit > 0).astype(int)
    vote = np.clip(.5 + (y - .5) * .6 + rng.normal(size=n) * .2, 0, 1)
    e = pd.DataFrame({"fold": np.arange(n) % 2, "set": np.where(np.arange(n) % 4 < 2, "calib", "test"), "label": y, "logit": logit, "pred": pred, "error": (pred != y).astype(float),
                      "case_agreement": np.where(pred == 1, vote, 1 - vote), "literature_margin": rng.normal(size=n), "supported_fraction": rng.random(n), "disagreement": rng.random(n), "confidence": .7})
    r = add_retrieval(e)
    assert ((r.B7 >= .5) == r.label).mean() > .85 > .65 > ((r.plain >= .5) == r.label).mean() and r.risk8.between(0, 1).all()


def test_human_ratings_on_five_levels_are_compared_with_the_automatic_check():
    sys.path.insert(0, str(ROOT / "experiments" / "04_evidence"))
    from labelling import agreement
    c = pd.DataFrame({"support": ["supported", "Partially supported", "contradicted", None], "auto": ["supported", "supported", "contradicted", "supported"]})
    assert "3 claims rated" in agreement(c) and "0.667" in agreement(c) and "1 of 2" in agreement(c)
    with pytest.raises(ValueError):
        agreement(c.assign(support="maybe"))
