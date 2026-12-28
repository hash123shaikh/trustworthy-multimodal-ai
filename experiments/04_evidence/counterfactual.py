"""Do explanations depend on their evidence? Remove, swap and contradict the literature for a sample of test patients."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from tmai.config import ROOT, load_config
from tmai.evaluation.report import markdown
from tmai.explainability.counterfactual import contradict, remove, swap
from tmai.pipeline import write_json

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--n", type=int, default=60)
    a = a.parse_args()
    cfg = load_config(a.config)
    from evidence import build, facts_for
    s, sup, ex = build(cfg, "explanations_counterfactual.jsonl")
    d = pd.read_parquet(s.out / "evidence" / "signals.parquet").query("set == 'test'").sort_values("key")
    d = d.groupby("cohort", group_keys=False)[d.columns.tolist()].apply(lambda g: g.sample(min(len(g), a.n // d.cohort.nunique()), random_state=cfg.seed))
    base = [(k, int(c), round(float(q), 2)) for k, c, q in zip(d.key, d.pred, d.confidence)]
    lit = {k: sup.bundle(facts_for(s, k)) for k, _, _ in base}
    edits = {"original": lambda k, i: lit[k], "removed": lambda k, i: remove(lit[k]),
             "swapped": lambda k, i: swap(lit[k], sup.index.passages, cfg.seed + i), "contradicted": lambda k, i: contradict(lit[k])}

    def know(claims):
        return [c["text"] for c in claims if c["type"] == "knowledge"]
    rows, texts = [], {}
    for name, f in edits.items():
        res = ex.run([(k, c, q, f(k, i)) for i, (k, c, q) in enumerate(base)], tag=f"{name}:")
        texts[name] = [know(r["kept"]) + know([x["claim"] for x in r["removed"]]) for r in res]
        same = [bool(set(x) & set(o)) for x, o in zip(texts[name], texts["original"]) if o]
        rows.append({"literature": name, "patients": len(res), "knowledge claims per patient": float(np.mean([len(x) for x in texts[name]])),
                     "with a kept knowledge claim": float(np.mean([bool(know(r["kept"])) for r in res])),
                     "repeats an original knowledge claim": float(np.mean(same)) if same else float("nan"),
                     "supported fraction": float(np.mean([r["supported_fraction"] for r in res]))})
    t = pd.DataFrame(rows)
    text = [f"# Counterfactual evidence tests: {cfg.task}", "", "A faithful explainer makes no knowledge claims when literature is removed, and does not repeat "
            "its original claims when the literature is swapped or contradicted. Support is an automatic check.", "", markdown(t)]
    (ROOT / "docs" / "results" / cfg.task / "counterfactual.md").write_text("\n".join(text) + "\n")
    write_json(s.out / "evidence" / "counterfactual.json", rows)
    print("\n".join(text), "\nCOUNTERFACTUAL_DONE")
