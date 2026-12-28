"""Blinded sheets for human judgement, and scoring once `*_filled.csv` files exist."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

from tmai.config import ROOT, load_config
from tmai.evaluation import metrics as M

OUT = ROOT / "labelling"
GUIDE = """# Labelling guide

Work without looking at model scores. Save finished sheets as `retrieval_filled.csv` and `claims_filled.csv`, then run
`python experiments/04_evidence/labelling.py --config experiments/configs/histology.yaml --score`.

- **retrieval.csv**, column `relevance`: 2 = states how this finding relates to adenocarcinoma or squamous cell carcinoma; 1 = related, but gives no such statement; 0 = not relevant.
- **claims.csv**, column `support`. Judge only whether the quoted source says it, not whether it is true:
  - supported: the source says all of it
  - partially supported: the source says one part, and is silent about another
  - contradicted: the source says the opposite
  - unsupported: the source does not say it
  - not verifiable: it cannot be checked with this source, for example a statement about one patient
- Ideally two people label independently.
"""


def sheets(cfg):
    from evidence import build

    from tmai.retrieval.facts import QUERY
    s, sup, _ = build(cfg)
    rng = np.random.default_rng(cfg.seed)
    phrases = sorted({f for f, *_ in json.loads((s.out / "evidence" / "finding_margins.json").read_text())})
    rows, runs = {}, {}
    for q in rng.choice(phrases, min(20, len(phrases)), replace=False):
        for mode in ("hybrid", "bm25", "dense"):
            h = sup.index.search(QUERY[cfg.task].format(q), 5, mode=mode)
            runs[f"{q}|{mode}"] = [x.evidence.id for x in h]
            for x in h[:3]:
                rows[(q, x.evidence.id)] = x.evidence.content
    r = pd.DataFrame([{"query": q, "passage_id": i, "passage": t, "relevance": ""} for (q, i), t in rows.items()])
    r.sample(frac=1, random_state=cfg.seed).to_csv(OUT / "retrieval.csv", index=False)
    (OUT / "retrieval_runs.json").write_text(json.dumps(runs))
    c, key = [], []
    for line in (s.out / "evidence" / "explanations.jsonl").read_text().splitlines():
        e = json.loads(line)
        for x, v in [(k, "supported") for k in e["kept"]] + [(k["claim"], k["verdict"]["status"]) for k in e["removed"]]:
            if x["type"] == "knowledge" and all(i in e["evidence"] for i in x["cites"]) and x["cites"]:
                c.append({"claim": x["text"], "source": "\n".join(e["evidence"][i]["content"] for i in x["cites"])})
                key.append(v)
    d = pd.DataFrame(c).assign(auto=key).drop_duplicates(["claim", "source"])
    d = d.groupby("auto", group_keys=False)[d.columns.tolist()].apply(lambda g: g.sample(min(len(g), 50), random_state=cfg.seed)).sample(frac=1, random_state=1)
    d.insert(0, "claim_id", [f"C{i:03d}" for i in range(len(d))])
    d[["claim_id", "claim", "source"]].assign(support="").to_csv(OUT / "claims.csv", index=False)
    d[["claim_id", "auto"]].to_csv(OUT / "claims_auto_do_not_open.csv", index=False)
    (OUT / "README.md").write_text(GUIDE)
    print("LABELLING", len(r), "query-passage pairs,", len(d), "claims")


def agreement(c: pd.DataFrame) -> str:
    """People use five levels and the study's check uses three, so both are reduced to: does the source say all of it?"""
    from tmai.reasoning.verifier import LEVELS
    person = c.support.str.strip().str.lower()
    if bad := sorted(set(person.dropna()) - set(LEVELS)):
        raise ValueError(f"unknown levels {bad}; use {', '.join(LEVELS)}")
    c = c.assign(support=person).dropna(subset="support")
    a, b = c.support == "supported", c.auto == "supported"
    return (f"{pd.crosstab(c.support, c.auto)}\n{len(c)} claims rated. Agreement {(a == b).mean():.3f}, kappa {cohen_kappa_score(a, b):.3f}. "
            f"Shown to users although not fully supported: {(b & ~a).sum()} of {b.sum()}")


def scores():
    if (f := OUT / "retrieval_filled.csv").exists():
        r = pd.read_csv(f)
        runs = json.loads((OUT / "retrieval_runs.json").read_text())
        for mode in ("hybrid", "bm25", "dense"):
            v = [M.ndcg_at_k(runs[f"{q}|{mode}"][:3], dict(zip(g.passage_id, g.relevance.astype(float))), 3) for q, g in r.groupby("query")]
            print(mode, "nDCG@3", round(float(np.nanmean(v)), 3))
    if (f := OUT / "claims_filled.csv").exists():
        print(agreement(pd.read_csv(f).merge(pd.read_csv(OUT / "claims_auto_do_not_open.csv"), on="claim_id")))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--score", action="store_true")
    a = a.parse_args()
    OUT.mkdir(exist_ok=True)
    scores() if a.score else sheets(load_config(a.config))
