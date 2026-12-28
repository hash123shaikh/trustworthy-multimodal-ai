"""Exploratory: do passage length, number of passages or a reranker change what the literature says about a patient? Development patients only.

Also writes the extra retrieval signals (reliability, journal variety, paper age, coverage) used by 05_abstention/uncertainty.py."""
import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from evidence import facts_for
from known_item import OUT, TODAY, body_index, vectors

from tmai.config import ROOT, load_config
from tmai.evaluation import metrics as M
from tmai.evaluation.report import markdown
from tmai.evaluation.stats import bootstrap_ci
from tmai.pipeline import load_study
from tmai.reasoning.models import Entailment
from tmai.retrieval.corpus import SPLITS, load_passages
from tmai.retrieval.facts import QUERY, LiteratureSupport
from tmai.retrieval.index import LiteratureIndex, MedCPT
from tmai.retrieval.reliability import search_features
from tmai.retrieval.rerank import MedCPTCrossEncoder, Reranked
from tmai.runs import start_run

SETTINGS = [("3 sentences", 8, False), ("3 sentences", 4, False), ("3 sentences", 16, False), ("3 sentences", 8, True),
            ("1 sentence", 8, False), ("5 sentences", 8, False), ("sections", 8, False), ("whole abstract", 8, False), ("whole abstract", 8, True)]


class Remember:
    """Each pair is checked once, whichever setting asks for it."""

    def __init__(self, nli):
        self.nli, self.seen = nli, {}

    def __call__(self, pairs):
        new = sorted({p for p in pairs if p not in self.seen}, key=lambda p: len(p[0]))
        if new:
            self.seen |= dict(zip(new, map(float, self.nli.entail(new))))
        return np.array([self.seen[p] for p in pairs])


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    cfg = load_config(a.parse_args().config)
    s, embed, entail, cross = load_study(cfg), MedCPT("query"), Remember(Entailment()), MedCPTCrossEncoder()
    run = start_run(cfg, s.out, "passages")
    t = s.table[s.table.role == "dev"]
    facts = {k: facts_for(s, k) for k in t.index}
    facts = {k: f for k, f in facts.items() if f}
    y, co = t.label.loc[list(facts)].to_numpy(int), t.cohort.loc[list(facts)].to_numpy(str)
    margins, supports, index = {}, {}, {}
    for split in SPLITS:
        p = load_passages(cfg.external_dir / "pubmed.jsonl", SPLITS[split])
        index[split] = LiteratureIndex(p, embed, vectors(cfg, split, p, True))
    for split, k, rerank in SETTINGS:
        sup = LiteratureSupport(Reranked(index[split], cross) if rerank else index[split], entail, cfg.task, k)
        margins[split, k, rerank] = np.array([sup.patient_margin(f, 1) for f in facts.values()])
        supports[split, k, rerank] = sup
        print(split, k, rerank, flush=True)
    ref, base, rows = margins[SETTINGS[0]], supports[SETTINGS[0]], []
    for key in SETTINGS:
        m, sup = margins[key], supports[key]
        own = bootstrap_ci(lambda i: M.auroc_within(y[i], m[i], co[i]), len(y), 1000)
        diff = bootstrap_ci(lambda i: M.auroc_within(y[i], m[i], co[i]) - M.auroc_within(y[i], ref[i], co[i]), len(y), 1000)
        rows.append({"passages": key[0], "number": key[1], "reranker": "yes" if key[2] else "no", "AUROC within hospitals": own["estimate"], "low": own["low"], "high": own["high"],
                     "difference": diff["estimate"], "diff low": diff["low"], "diff high": diff["high"],
                     "findings with a clear passage": float(np.mean([v["strength"] > 0.2 for v in sup.cache.values()])),
                     "same direction as registered": float(np.mean([np.sign(v["margin"]) == np.sign(base.cache[f]["margin"]) for f, v in sup.cache.items()]))})
    table = pd.DataFrame(rows)
    saved = pd.read_parquet(s.out / "evidence" / "signals.parquet").query("set == 'test'").set_index("key")
    old = (saved.literature_margin * np.where(saved.pred == 1, 1, -1)).reindex(list(facts))
    gap = float(np.nanmax(np.abs(old.to_numpy() - ref)))
    if gap > 0.02:
        raise RuntimeError(f"the registered literature margin was not reproduced (largest difference {gap:.4f})")

    ix, v = body_index(cfg, "3 sentences", embed)
    at, model = {p.id: i for i, p in enumerate(ix.passages)}, joblib.load(OUT / "reliability.joblib")
    phrases = sorted(base.cache)
    f = pd.DataFrame([search_features(ix, v, at, QUERY[cfg.task].format(p), TODAY)[0] for p in phrases], index=phrases)
    f["lit_reliability"], f["lit_coverage"] = model.predict(f), [float(base.cache[p]["strength"] > 0.2) for p in phrases]
    f = f.rename(columns={"journal_variety": "lit_variety", "paper_age": "lit_age"})
    f.to_parquet(run.dir / "findings.parquet")
    cols = ["lit_reliability", "lit_variety", "lit_age", "lit_coverage"]
    pd.DataFrame({k: f.loc[[e.meta["phrase"] for e in v], cols].mean() for k, v in facts.items()}).T.rename_axis("key").reset_index().to_parquet(run.dir / "patients.parquet")
    extra = pd.DataFrame([{"signal": c, "mean": float(f[c].mean()), "lowest": float(f[c].min()), "highest": float(f[c].max())} for c in cols])
    text = [f"# Passage length, number and reranking: {cfg.task}", "", "**Exploratory**, added after the main results were known. Development patients. Generated by `experiments/04_evidence/passages.py`.", "",
            "For each patient, the literature margin says which diagnosis the retrieved passages favour. No patient label is used to compute it. "
            "AUROC: does it point to the true diagnosis? 0.5 = no better than chance. First row: the registered setting.", "", markdown(table), "",
            "## Extra retrieval signals", "", f"{len(f)} different findings. Used in [the uncertainty report](uncertainty.md). `lit_reliability` was learned from [known-article questions](../known_item.md), "
            "which are longer than these findings, so its level may be off. `lit_age`: median age of the papers in years. `lit_coverage`: share of findings with a clear passage.", "", markdown(extra)]
    (ROOT / "docs" / "results" / cfg.task / "passages.md").write_text("\n".join(text) + "\n")
    run.finish({"settings": rows, "signals": extra.to_dict("records"), "largest_difference_from_saved_run": gap})
    print("\n".join(text))
