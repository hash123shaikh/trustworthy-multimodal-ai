"""Phases 7-8 for repeat 0: literature margins and verified explanations for every calibration and test patient."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from tmai.config import load_config
from tmai.data.images import cached_ct
from tmai.pipeline import class_name, features_file, load_study
from tmai.reasoning.explain import explain, verify_all
from tmai.reasoning.models import Entailment, VisionLanguage, ct_montage
from tmai.reasoning.prompt import ParseError, build_prompt, parse_claims
from tmai.reasoning.verifier import Verifier
from tmai.retrieval.corpus import load_passages
from tmai.retrieval.facts import LiteratureSupport, patient_facts
from tmai.retrieval.index import LiteratureIndex, MedCPT


def literature_index(cfg, passages):
    f = cfg.cache_dir / "passage_vectors.npy"
    if not f.exists():
        np.save(f, MedCPT("article")([[p.meta["title"], p.content] for p in passages]))
    return LiteratureIndex(passages, MedCPT("query"), np.load(f))


def facts_for(study, key):
    row = study.table.loc[key, list(study.cohort.features)].astype(float).to_dict()
    return patient_facts(key, row, study.readings.get(key))


class Explainer:
    """Explanations are cached by patient, predicted class and rounded probability."""

    def __init__(self, study, support, nli, store: Path, images: bool = True):
        self.s, self.support, self.v, self.store = study, support, Verifier(nli), store
        self.vlm, self.images = None, images
        self.done = {}
        if store.exists():
            for line in store.read_text().splitlines():
                r = json.loads(line)
                self.done[r["id"]] = r

    def prompt(self, key, pred, prob, literature=None):
        facts = facts_for(self.s, key)
        reading_first = sorted(facts, key=lambda f: -self.support.finding(f.meta["phrase"])["strength"])[:8]
        lit = self.support.bundle(facts) if literature is None else literature
        return build_prompt(reading_first, lit, class_name(self.s.cfg.task, pred), prob, f"run:{self.s.cfg.task}:{self.s.cfg.sha256()[:8]}")

    def reverify(self):
        """Check the stored replies again with the current rules. Nothing is generated. The old file is kept."""
        rows = []
        for r in self.done.values():
            p = self.prompt(r["key"], r["pred"], r["prob"])
            if {a: x.id for a, x in p.alias.items()} != r["evidence_ids"]:
                raise RuntimeError(f"evidence changed for {r['id']}")
            try:
                rows.append(r | verify_all(parse_claims(r["raw"], p), p, self.v, r["raw"]).to_json())
            except ParseError:
                rows.append(r)
        self.store.rename(self.store.with_suffix(".before_reverify.jsonl"))
        self.store.write_text("".join(json.dumps(r) + "\n" for r in rows))
        self.done = {r["id"]: r for r in rows}

    def run(self, jobs, batch=2, tag=""):
        """jobs: (key, predicted class, probability of that class[, literature])."""
        todo = {}
        for j in jobs:
            i = f"{tag}{j[0]}:{j[1]}:{j[2]:.2f}"
            if i not in self.done:
                todo[i] = j
        items = sorted(todo.items())
        if items and self.vlm is None:
            self.vlm = VisionLanguage()
        for b in range(0, len(items), batch):
            chunk = items[b:b + batch]
            prompts = [self.prompt(*j) for _, j in chunk]
            torch.cuda.empty_cache()  # the GPU is nearly full: hand back what the entailment model cached
            im = [ct_montage(cached_ct(j[0], self.s.cfg.ready_dir / self.s.cohort.ct_paths[j[0]], self.s.cfg.image, self.s.cfg.cache_dir))
                  for _, j in chunk] if self.images else None
            for (i, j), p, e in zip(chunk, prompts, explain(prompts, self.vlm, self.v, im)):
                r = {"id": i, "key": j[0], "pred": j[1], "prob": j[2], "evidence_ids": {a: x.id for a, x in p.alias.items()},
                     "evidence": {x.id: {"kind": x.kind.value, "content": x.content, "origin": x.source.origin, "locator": x.source.locator,
                                         "sha256": x.source.sha256, **{k: x.meta[k] for k in ("title", "journal", "year", "field") if k in x.meta}}
                                  for x in p.alias.values()}, **e.to_json()}
                self.done[i] = r
                with open(self.store, "a") as f:
                    f.write(json.dumps(r) + "\n")
            print(f"{tag or 'main'} {min(b + batch, len(items))}/{len(items)}", flush=True)
        return [self.done[f"{tag}{j[0]}:{j[1]}:{j[2]:.2f}"] for j in jobs]


def build(cfg, name="explanations.jsonl"):
    s = load_study(cfg)
    nli = Entailment()
    ix = literature_index(cfg, load_passages(cfg.external_dir / "pubmed.jsonl"))
    sup = LiteratureSupport(ix, nli.entail, cfg.task)
    out = s.out / "evidence"
    out.mkdir(parents=True, exist_ok=True)
    return s, sup, Explainer(s, sup, nli, out / name)


def signals(s, sup, ex, df):
    """Add literature_margin and supported_fraction to a frame with key, pred, confidence."""
    df = df.copy()
    df["literature_margin"] = [sup.patient_margin(facts_for(s, k), c) for k, c in zip(df.key, df.pred)]
    res = ex.run([(k, int(c), round(float(q), 2)) for k, c, q in zip(df.key, df.pred, df.confidence)])
    df["supported_fraction"] = [r["supported_fraction"] for r in res]
    df["parse_failed"] = [r["parse_failed"] for r in res]
    return df


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--limit", type=int)
    a.add_argument("--reverify", action="store_true", help="check stored replies again before continuing")
    a = a.parse_args()
    cfg = load_config(a.config)
    s, sup, ex = build(cfg)
    if a.reverify:
        ex.reverify()
    d = pd.read_parquet(s.out / "fusion" / "primary.parquet").query("repeat == 0")
    if a.limit:
        d = d.head(a.limit)
    r = signals(s, sup, ex, d)
    if not a.limit:
        r.to_parquet(s.out / "evidence" / "signals.parquet")
        m = sorted(((p, round(v["margin"], 3), round(v["strength"], 3)) for p, v in sup.cache.items()), key=lambda x: -abs(x[1]))
        (s.out / "evidence" / "finding_margins.json").write_text(json.dumps(m, indent=1))
    print(r[["cohort", "pred", "literature_margin", "supported_fraction", "parse_failed"]].describe().to_string())
    print("EVIDENCE_DONE", len(r), flush=True)
