"""Exploratory: other fusion methods, a boosted clinical baseline, calibration methods, and uncertainty signals. Development patients only."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import HistGradientBoostingClassifier

from tmai.config import ROOT, load_config
from tmai.evaluation import metrics as M
from tmai.evaluation.report import markdown
from tmai.evaluation.stats import bootstrap_ci, mcnemar
from tmai.fusion.attention import dropout_logits, ensemble_logits, train_fusion
from tmai.fusion.variants import FUSIONS
from tmai.models.baselines import fit_logistic
from tmai.models.tabular import FoldFeatures, balance_weights
from tmai.pipeline import SEEDS, _batch, add_audit, load_study
from tmai.retrieval.cases import CaseIndex
from tmai.runs import start_run
from tmai.types import Modality
from tmai.uncertainty.calibration import Isotonic, Temperature, mutual_information, sigmoid
from tmai.uncertainty.shift import TrainingDistance


def fold_scores(s, fold) -> pd.DataFrame:
    """Same folds, seeds and settings as the registered model, so only the fusion method differs."""
    t, ff = s.table, FoldFeatures(s.raw, fold.train)
    tr, ca, te = (sorted(x) for x in (fold.train, fold.calib, fold.test))
    b, keys, n = _batch(s, ff, tr), [*ca, *te], len(ca)
    e, y = _batch(s, ff, keys), t.label
    w = balance_weights(t.loc[tr].cohort, y.loc[tr])
    yc = y.loc[ca].to_numpy(int)
    out = pd.DataFrame({"repeat": fold.repeat, "fold": fold.fold, "key": keys, "set": ["calib"] * n + ["test"] * len(te)})
    for name, kind in FUSIONS.items():
        models = [train_fusion(b, ff.dims, torch.tensor(w, dtype=torch.float32), seed=s.cfg.seed + 1000 * fold.repeat + 100 * fold.fold + i, kind=kind) for i in range(SEEDS)]
        z = ensemble_logits(models, e).numpy()
        m = z.mean(0)
        out[f"p:{name}"] = Temperature().fit(m[:n], yc).predict(m)
        if name == "attention":
            out["cal:none"], out["cal:temperature"], out["cal:isotonic"] = sigmoid(m), out["p:attention"], Isotonic().fit(m[:n], yc).predict(m)
            out["mutual_information"] = mutual_information(z)
            out["mc_dropout"] = sigmoid(dropout_logits(models, e, seed=s.cfg.seed).numpy()).std(1).mean(0)
    x = ff.vectors[Modality.CLINICAL]
    boost = HistGradientBoostingClassifier(max_iter=100, max_depth=3, learning_rate=0.05, min_samples_leaf=10, random_state=0)
    out["p:clinical, boosted trees"] = boost.fit(x.loc[tr], y.loc[tr].astype(int), sample_weight=w).predict_proba(x.loc[keys])[:, 1]
    out["p:clinical, logistic"] = fit_logistic(x.loc[tr], t, True).predict_proba(x.loc[keys].to_numpy())[:, 1]
    out["shift"] = TrainingDistance(ff.vectors, tr).score(keys).to_numpy()
    out["missing_types"] = (~e.present).sum(1).numpy()
    cases = CaseIndex(ff, y, tr)
    top = [cases.search(k).similarity.to_numpy() if k in cases.x.index else np.full(10, np.nan) for k in keys]
    out["case_similarity"], out["case_gap"] = [v.mean() for v in top], [v[0] - v[1] for v in top]
    return out


def job(args):
    torch.set_num_threads(1)
    path, i = args
    s = job.study = getattr(job, "study", None) or load_study(load_config(path))
    return fold_scores(s, s.folds[i])


def within(y, p, cohort) -> float:
    """Mean of the AUROCs inside each hospital, so knowing the hospital does not help."""
    return float(np.mean([M.auroc(y[cohort == c], p[cohort == c]) for c in np.unique(cohort)]))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--workers", type=int, default=6)
    a = a.parse_args()
    cfg = load_config(a.config)
    s = load_study(cfg)
    run = start_run(cfg, s.out, "comparison")
    with ProcessPoolExecutor(a.workers, mp_context=get_context("spawn")) as ex:
        d = pd.concat(ex.map(job, [(a.config, i) for i in range(len(s.folds))]), ignore_index=True)
    saved = pd.read_parquet(s.out / "fusion" / "primary.parquet").set_index(["repeat", "fold", "key"]).p
    gap = float(np.abs(d.set_index(["repeat", "fold", "key"])["p:attention"] - saved).max())
    if gap > 1e-3:
        raise RuntimeError(f"the registered model was not reproduced (largest difference {gap:.4f})")
    d.to_parquet(run.dir / "patients.parquet")
    names = [c for c in d if c.startswith(("p:", "cal:"))]
    te = d[d.set == "test"].groupby("key")[names].mean().join(s.table[["cohort", "label"]])
    y, co = te.label.to_numpy(int), te.cohort.to_numpy(str)
    ref, rows = te["p:attention"].to_numpy(), []
    for c in (x for x in names if x.startswith("p:")):
        p = te[c].to_numpy()
        own = bootstrap_ci(lambda i: within(y[i], p[i], co[i]), len(y), 1000)
        diff = bootstrap_ci(lambda i: within(y[i], p[i], co[i]) - within(y[i], ref[i], co[i]), len(y), 1000)
        rows.append({"model": c[2:] + (" (registered)" if c == "p:attention" else ""), "AUROC within hospitals": own["estimate"], "low": own["low"], "high": own["high"],
                     "difference": diff["estimate"], "diff low": diff["low"], "diff high": diff["high"], "brier": M.brier(y, p),
                     **M.at_threshold(y, p), "McNemar p": mcnemar((p >= 0.5) != y, (ref >= 0.5) != y)["p"]})
    fusion = pd.DataFrame(rows)
    one = d[(d.set == "test") & (d.repeat == 0)].merge(s.table[["cohort", "label"]], left_on="key", right_index=True)
    cal = pd.DataFrame([{"calibration": c[4:], "group": g, "patients": len(x), "brier": M.brier(x.label, x[c]), "ECE": M.ece(x.label, x[c]),
                         "adaptive ECE": M.ece(x.label, x[c], adaptive=True), **M.calibration_line(x.label, x[c])}
                        for c in names if c.startswith("cal:") for g, x in [("all", one), *one.groupby("cohort")]])
    text = [f"# Fusion and calibration methods compared: {cfg.task}", "", "**Exploratory**, added after the main results were known. Development patients, out-of-fold. "
            "Generated by `experiments/03_prediction/compare_fusion.py`.", "", "## Fusion methods", "",
            "Difference = method minus the registered attention fusion. Mean of 5 repeats, 5 seeds each. No tuning and no correction for multiple comparisons.", "",
            markdown(fusion), "", "## Calibration methods", "", "Attention fusion, repeat 0. Ideal: slope 1, intercept 0.", "", markdown(cal)]
    (ROOT / "docs" / "results" / cfg.task / "fusion_methods.md").write_text("\n".join(text) + "\n")
    run.finish({"fusion": fusion.to_dict("records"), "calibration": cal.to_dict("records"), "largest_difference_from_saved_run": gap})
    print("\n".join(text))
