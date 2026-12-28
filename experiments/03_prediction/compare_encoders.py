"""Exploratory: other frozen image and text encoders, alone and inside the registered fusion. Development patients only."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import pandas as pd
import torch

from tmai.config import ROOT, load_config
from tmai.evaluation import metrics as M
from tmai.evaluation.report import markdown
from tmai.evaluation.stats import bootstrap_ci
from tmai.models.baselines import design_modality, fit_logistic, out_of_fold, patient_mean
from tmai.models.encoders import IMAGE, TEXT
from tmai.models.tabular import FoldFeatures, RawFeatures
from tmai.pipeline import Study, load_study, run_fold
from tmai.runs import start_run
from tmai.types import Modality

NAMES = {Modality.IMAGE: {"registered": "CT-FM (registered)", **IMAGE},
         Modality.TEXT: {"registered": "MedCPT (registered)", "bioclinicalbert": "BioClinicalBERT", "pubmedbert": "PubMedBERT", "bert": "general BERT"}}
assert set(TEXT) < set(NAMES[Modality.TEXT])


def with_encoder(s: Study, m: Modality, name: str) -> RawFeatures:
    """The study's inputs with one encoder exchanged. Exactly the same patients have the data type."""
    own = s.raw.frames[m]
    if name == "registered":
        return RawFeatures({**s.raw.frames, m: own.loc[own.index.isin(set(s.cohort.role("dev").key))]})
    f = s.cfg.cache_dir / (f"image_{name}_{s.cfg.image.sha256()[:10]}.parquet" if m is Modality.IMAGE else f"text_{name}.parquet")
    dev = own.index[own.index.isin(set(s.cohort.role("dev").key))]
    return RawFeatures({**s.raw.frames, m: pd.read_parquet(f).loc[dev]})


def job(args):
    torch.set_num_threads(1)
    path, m, name, what = args
    s = load_study(load_config(path))
    raw = with_encoder(s, m, name)
    if what == "alone":
        return args, patient_mean(out_of_fold(s.cohort, s.folds, design_modality(raw, m), True), s.cohort).reset_index()
    if what == "transfer":
        t, rows = s.table, []
        dev = set(s.cohort.role("dev").key)
        for a, b in (("lung1", "radiogenomics"), ("radiogenomics", "lung1")):
            tr, te = ([k for k in raw.frames[m].index if k in dev and t.cohort[k] == c] for c in (a, b))
            x = FoldFeatures(RawFeatures({m: raw.frames[m]}), tr).vectors[m]
            p = fit_logistic(x.loc[tr], t, False).predict_proba(x.loc[te].to_numpy())[:, 1]
            r = bootstrap_ci(lambda i, y=t.loc[te].label.to_numpy(int): M.auroc(y[i], p[i]), len(te), 1000)
            rows.append({"train": a, "test": b, "patients": len(te), "AUROC": r["estimate"], "low": r["low"], "high": r["high"]})
        return args, pd.DataFrame(rows)
    s.raw = raw
    d = pd.concat([run_fold(s, f) for f in s.folds if f.repeat == 0])
    return args, d[d.set == "test"].set_index("key")[["p"]].join(s.table[["cohort", "label"]]).reset_index()


def table(parts: dict, names: dict) -> pd.DataFrame:
    base, rows = parts["registered"].set_index("key").sort_index(), []
    y, c, ref = base.label.to_numpy(int), base.cohort.to_numpy(str), base.p.to_numpy()
    for n, label in names.items():
        d = parts[n].set_index("key").sort_index()
        if list(d.index) != list(base.index):
            raise RuntimeError(f"{n}: not the same patients")
        p = d.p.to_numpy()
        own = bootstrap_ci(lambda i: M.auroc_within(y[i], p[i], c[i]), len(y), 1000)
        diff = bootstrap_ci(lambda i: M.auroc_within(y[i], p[i], c[i]) - M.auroc_within(y[i], ref[i], c[i]), len(y), 1000)
        rows.append({"encoder": label, "patients": len(y), "AUROC within hospitals": own["estimate"], "low": own["low"], "high": own["high"],
                     "difference": diff["estimate"], "diff low": diff["low"], "diff high": diff["high"]})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--workers", type=int, default=8)
    a = a.parse_args()
    cfg = load_config(a.config)
    s = load_study(cfg)
    run = start_run(cfg, s.out, "encoders")
    kinds = ["alone", "fusion"] + (["transfer"] if s.cohort.role("dev").cohort.nunique() > 1 else [])
    jobs = [(a.config, m, n, k) for m in NAMES for n in NAMES[m] for k in kinds if not (k == "transfer" and m is Modality.TEXT)]
    with ProcessPoolExecutor(a.workers, mp_context=get_context("spawn")) as ex:
        res = {j[1:]: d for j, d in ex.map(job, jobs)}
    saved = pd.read_parquet(s.out / "fusion" / "primary.parquet").query("repeat == 0 and set == 'test'").set_index("key").p
    gap = float((res[(Modality.IMAGE, "registered", "fusion")].set_index("key").p - saved).abs().max())
    if gap > 1e-3:
        raise RuntimeError(f"the registered model was not reproduced (largest difference {gap:.4f})")
    pd.concat([d.assign(modality=m.value, encoder=n, use=k) for (m, n, k), d in res.items() if k != "transfer"]).to_parquet(run.dir / "patients.parquet")
    text = [f"# Image and text encoders compared: {cfg.task}", "", "**Exploratory**, added after the main results were known. Development patients, out-of-fold, all encoders frozen. "
            "Generated by `experiments/03_prediction/compare_encoders.py`.", "",
            "Difference = encoder minus the registered one, same patients. No tuning and no correction for multiple comparisons."]
    out = {}
    for m, title in ((Modality.IMAGE, "Image"), (Modality.TEXT, "Text")):
        for k, how in (("alone", "alone (logistic regression, mean of 5 repeats)"), ("fusion", "inside the registered fusion (repeat 0)")):
            t = table({n: res[(m, n, k)] for n in NAMES[m]}, NAMES[m])
            out[f"{m.value}_{k}"] = t.to_dict("records")
            text += ["", f"## {title} encoders {how}", "", markdown(t)]
    if "transfer" in kinds:
        t = pd.concat([res[(Modality.IMAGE, n, "transfer")].assign(encoder=v) for n, v in NAMES[Modality.IMAGE].items()])
        t = t[["encoder", *[c for c in t if c != "encoder"]]]
        out["transfer"] = t.to_dict("records")
        text += ["", "## Do image features work in another hospital?", "", "Trained on one development hospital, tested on the other.", "", markdown(t)]
    (ROOT / "docs" / "results" / cfg.task / "encoders.md").write_text("\n".join(text) + "\n")
    run.finish(out | {"largest_difference_from_saved_run": gap})
    print("\n".join(text))
