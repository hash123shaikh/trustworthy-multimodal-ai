"""Exploratory: baselines B1 to B8 on the same patients and folds. Development patients with CT, repeat 0."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression

from tmai.config import ROOT, load_config
from tmai.evaluation import metrics as M
from tmai.evaluation.report import markdown
from tmai.evaluation.stats import bootstrap_ci
from tmai.fusion.attention import ensemble_logits, train_fusion
from tmai.fusion.variants import GatedFusion
from tmai.models.tabular import FoldFeatures, RawFeatures, balance_weights
from tmai.pipeline import SEEDS, _batch, load_study
from tmai.runs import start_run
from tmai.types import Modality
from tmai.uncertainty.calibration import Temperature
from tmai.uncertainty.selectors import SELECTORS, Selector

INPUTS = ["logit", "case_vote", "literature_vote"]


def toward_class_1(d: pd.DataFrame) -> pd.DataFrame:
    """Evidence is stored for the predicted class; turn it so that high always means class 1. Unknown counts as neutral."""
    one = d.pred == 1
    return d.assign(case_vote=np.where(one, d.case_agreement, 1 - d.case_agreement) - 0.5, literature_vote=np.where(one, 1, -1) * d.literature_margin).fillna({"case_vote": 0.0, "literature_vote": 0.0})


def add_retrieval(d: pd.DataFrame) -> pd.DataFrame:
    """B7: logistic regression on the fusion output and the two retrieval votes, fitted on calibration patients. `plain` uses the fusion output only."""
    out = []
    for _, g in toward_class_1(d).groupby("fold"):
        ca, te = g[g.set == "calib"], g[g.set == "test"].copy()
        sd = ca[INPUTS].std().replace(0, 1).fillna(1)
        for name, cols in (("plain", INPUTS[:1]), ("B7", INPUTS)):
            m = LogisticRegression(C=0.5, max_iter=2000).fit(ca[cols] / sd[cols], ca.label.astype(int))
            te[name] = m.predict_proba(te[cols] / sd[cols])[:, 1]
            if name == "B7":
                p = m.predict_proba(ca[cols] / sd[cols])[:, 1]
                fit = ca.assign(confidence=np.maximum(p, 1 - p), error=((p >= 0.5) != ca.label).astype(float))
                te["risk8"] = Selector(SELECTORS["joint"]).fit(fit).risk(te.assign(confidence=np.maximum(te.B7, 1 - te.B7)))
        out.append(te)
    return pd.concat(out)


def gated_ct_clinical(s) -> pd.Series:
    raw, t, out = RawFeatures({m: s.raw.frames[m] for m in (Modality.IMAGE, Modality.CLINICAL)}), s.table, []
    for f in (f for f in s.folds if f.repeat == 0):
        ff, (tr, ca, te) = FoldFeatures(raw, f.train), (sorted(x) for x in (f.train, f.calib, f.test))
        w = torch.tensor(balance_weights(t.loc[tr].cohort, t.label.loc[tr]), dtype=torch.float32)
        models = [train_fusion(_batch(s, ff, tr), ff.dims, w, seed=s.cfg.seed + 100 * f.fold + i, kind=GatedFusion) for i in range(SEEDS)]
        z = {n: ensemble_logits(models, _batch(s, ff, k)).numpy().mean(0) for n, k in (("ca", ca), ("te", te))}
        out.append(pd.Series(Temperature().fit(z["ca"], t.label.loc[ca].to_numpy(int)).predict(z["te"]), index=te))
    return pd.concat(out)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    cfg = load_config(a.parse_args().config)
    s = load_study(cfg)
    run = start_run(cfg, s.out, "ladder")
    d = add_retrieval(pd.read_parquet(s.out / "evidence" / "signals.parquet")).set_index("key")
    d = d.join(pd.read_parquet(s.out / "cnn" / "patients.parquet").set_index("key")[["p:3D CNN", "p:3D CNN + clinical", "p:ResNet-18, fine-tuned"]], how="inner")
    c = pd.read_parquet(s.out / "comparison" / "patients.parquet").query("repeat == 0 and set == 'test'").set_index("key")
    d = d.join(c[["p:clinical, logistic", "p:clinical, boosted trees"]])
    d["gated"] = gated_ct_clinical(s)
    steps = {"B1 clinical, logistic regression": "p:clinical, logistic", "B2 clinical, boosted trees": "p:clinical, boosted trees", "B3 CT, fine-tuned ResNet-18": "p:ResNet-18, fine-tuned",
             "B3 CT, 3D CNN": "p:3D CNN", "B4 CT + clinical, 3D CNN": "p:3D CNN + clinical", "B5 CT + clinical, gated fusion": "gated", "B6 all data types, registered fusion": "p",
             "B6 refitted (comparator for B7)": "plain", "B7 B6 + retrieval votes": "B7"}
    y, co = d.label.to_numpy(int), d.cohort.to_numpy(str)
    p = {n: d[v].to_numpy(float) for n, v in steps.items()}
    risk = {n: -np.maximum(v, 1 - v) for n, v in p.items()}
    p["B8 B7 + joint uncertainty"], risk["B8 B7 + joint uncertainty"] = p["B7 B6 + retrieval votes"], d.risk8.to_numpy()
    rows = []
    for n in p:
        e, q = ((p[n] >= 0.5) != y).astype(float), p[n]
        ci = bootstrap_ci(lambda i: M.auroc_within(y[i], q[i], co[i]), len(y), 1000)
        rows.append({"step": n, "AUROC within hospitals": ci["estimate"], "low": ci["low"], "high": ci["high"], "brier": M.brier(y, q), "error, all answered": float(e.mean()),
                     "error, 80% answered": M.risk_at_coverage(e, risk[n]), "AURC": M.aurc(e, risk[n])})
    b7, b6 = p["B7 B6 + retrieval votes"], p["B6 refitted (comparator for B7)"]
    e7, r7, r8 = ((b7 >= 0.5) != y).astype(float), risk["B7 B6 + retrieval votes"], risk["B8 B7 + joint uncertainty"]
    b1, full = p["B1 clinical, logistic regression"], p["B6 all data types, registered fusion"]
    diff = pd.DataFrame([{"comparison": "B6 minus B1", "measure": "AUROC within hospitals (higher is better)", **bootstrap_ci(lambda i: M.auroc_within(y[i], full[i], co[i]) - M.auroc_within(y[i], b1[i], co[i]), len(y), 2000)},
                         {"comparison": "B7 minus B6 refitted", "measure": "AUROC within hospitals (higher is better)", **bootstrap_ci(lambda i: M.auroc_within(y[i], b7[i], co[i]) - M.auroc_within(y[i], b6[i], co[i]), len(y), 2000)},
                         {"comparison": "B8 minus B7", "measure": "AURC (lower is better)", **bootstrap_ci(lambda i: M.aurc(e7[i], r8[i]) - M.aurc(e7[i], r7[i]), len(y), 2000)}])
    cover = pd.DataFrame([{"answered": f"{k:.0%}", **{n[:2]: M.risk_at_coverage(((p[n] >= 0.5) != y).astype(float), risk[n], k) for n in ("B1 clinical, logistic regression", "B6 all data types, registered fusion", "B7 B6 + retrieval votes", "B8 B7 + joint uncertainty")}}
                          for k in (1.0, 0.9, 0.8, 0.7, 0.6)])
    text = [f"# Baselines B1 to B8: {cfg.task}", "", f"**Exploratory**, added after the main results were known. {len(d)} development patients with CT, repeat 0, out-of-fold. Generated by `experiments/05_abstention/ladder.py`.", "",
            "B4 is a CNN trained for this study. It is not the project owner's own two-year-failure CNN, which uses other patients.", "", markdown(pd.DataFrame(rows)), "", "## What did each addition bring?", "", markdown(diff), "",
            "## Error at other abstention thresholds", "", markdown(cover)]
    (ROOT / "docs" / "results" / cfg.task / "ladder.md").write_text("\n".join(text) + "\n")
    d.reset_index()[["key", "p", "plain", "B7", "risk8", "gated"]].to_parquet(run.dir / "patients.parquet")
    run.finish({"steps": rows, "differences": diff.to_dict("records"), "coverage": cover.to_dict("records")})
    print("\n".join(text))
