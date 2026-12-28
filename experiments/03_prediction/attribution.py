"""Exploratory: exact Shapley values per data type and per clinical variable, and activation maps of the frozen CT encoder."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.decomposition import PCA
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from tmai.config import ROOT, load_config
from tmai.data.images import cached_ct, crop_mask, preprocess_ct
from tmai.evaluation.report import markdown
from tmai.explainability.attribution import class_map, map_agreement, shapley
from tmai.fusion.attention import ensemble_logits, train_fusion
from tmai.models.baselines import fit_logistic
from tmai.models.tabular import FoldFeatures, balance_weights
from tmai.pipeline import SEEDS, _batch, load_study
from tmai.runs import start_run
from tmai.types import MODALITIES, Modality


def fold_shapley(args):
    """Fusion logits with every subset of data types hidden. With nothing known, the output is the mean over training patients."""
    torch.set_num_threads(1)
    path, i = args
    s = load_study(load_config(path))
    fold, t, y = s.folds[i], s.table, s.table.label
    ff = FoldFeatures(s.raw, fold.train)
    tr, te = sorted(fold.train), sorted(fold.test)
    b, e = _batch(s, ff, tr), _batch(s, ff, te)
    w = torch.tensor(balance_weights(t.loc[tr].cohort, y.loc[tr]), dtype=torch.float32)
    models = [train_fusion(b, ff.dims, w, seed=s.cfg.seed + 1000 * fold.repeat + 100 * fold.fold + j) for j in range(SEEDS)]
    base = float(ensemble_logits(models, b).mean())

    def value(known: frozenset) -> np.ndarray:
        keep = e.present & torch.tensor([m in known for m in MODALITIES])
        some, z = keep.any(1), np.full(len(te), base)
        if some.any():
            part = replace(e, inputs={m: x[some] for m, x in e.inputs.items()}, present=keep[some], label=e.label[some])
            z[some.numpy()] = ensemble_logits(models, part).mean(0).numpy()
        return z
    phi = shapley(MODALITIES, value)
    full = value(frozenset(MODALITIES))
    if not np.allclose(sum(phi.values()) + base, full, atol=1e-4):
        raise RuntimeError("Shapley values do not add up")
    out = pd.DataFrame({m.value: v for m, v in phi.items()}, index=te).where(e.present.numpy())
    x = ff.vectors[Modality.CLINICAL]
    model = fit_logistic(x.loc[tr], t, True)
    clin = pd.DataFrame((x.loc[te].to_numpy() - x.loc[tr].to_numpy().mean(0)) * model.coef_[0], index=te, columns=list(s.cohort.features))
    return out.assign(logit=full, base=base), clin


def ctfm_maps(s, fold_of: dict) -> pd.DataFrame:
    """Each patient's map uses the classifier of the fold in which this patient was a test patient."""
    from lighter_zoo import SegResEncoder
    net = SegResEncoder.from_pretrained("project-lighter/ct_fm_feature_extractor").cuda().eval()
    z, t, weights = s.raw.frames[Modality.IMAGE], s.table, {}
    for f in (f for f in s.folds if f.repeat == 0):
        tr = z.loc[z.index.isin(f.train)]
        pipe = make_pipeline(StandardScaler(), PCA(32, random_state=0), StandardScaler()).fit(tr.to_numpy(np.float64))
        v = pd.DataFrame(pipe.transform(tr.to_numpy(np.float64)), index=tr.index)
        clf = fit_logistic(v, t, True)
        w = (clf.coef_[0] / pipe[2].scale_) @ pipe[1].components_ / pipe[0].scale_
        weights[f.fold] = (w, pipe, clf)
    ix = pd.read_csv(s.cfg.ready_dir / "image_index.csv").set_index("patient_id").gtv_path.dropna()
    keys = [k for k in fold_of if k in z.index and s.cohort.patient_ids[k] in ix.index]
    from concurrent.futures import ThreadPoolExecutor

    def one(k):
        info = {}
        x = preprocess_ct(s.cfg.ready_dir / s.cohort.ct_paths[k], s.cfg.image, info)
        try:
            m = crop_mask(s.cfg.ready_dir / ix[s.cohort.patient_ids[k]], info["box"], s.cfg.image)
        except RuntimeError:
            return None
        return (cached_ct(k, Path(), s.cfg.image, s.cfg.cache_dir), m) if m.shape == x.shape and m.sum() > 0 else None
    rows, rng = [], np.random.default_rng(s.cfg.seed)
    with ThreadPoolExecutor(6) as ex:
        for k, got in zip(keys, ex.map(one, keys)):
            if got is None:
                continue
            with torch.no_grad(), torch.autocast("cuda", torch.float16):
                maps = net(got[0][None].cuda())[-1][0].float().cpu()
            tumour = F.adaptive_avg_pool3d(got[1][None], maps.shape[1:])[0, 0]
            w, pipe, clf = weights[fold_of[k]]
            pred = int(clf.predict_proba(pipe.transform(z.loc[[k]].to_numpy(np.float64)))[0, 1] >= 0.5)
            for name, v in (("trained", w), ("untrained classifier", rng.normal(size=len(w)) * w.std())):
                rows.append({"key": k, "classifier": name, **map_agreement(class_map(maps, torch.tensor(v, dtype=torch.float32), pred), tumour)})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    cfg = load_config(a.parse_args().config)
    s = load_study(cfg)
    run = start_run(cfg, s.out, "attribution")
    first = [i for i, f in enumerate(s.folds) if f.repeat == 0]
    with ProcessPoolExecutor(5, mp_context=get_context("spawn")) as ex:
        parts = list(ex.map(fold_shapley, [(ROOT / "experiments" / "configs" / f"{cfg.task}.yaml", i) for i in first]))
    phi, clin = pd.concat([p for p, _ in parts]).sort_index(), pd.concat([c for _, c in parts]).sort_index()
    phi, co = phi.join(s.table[["cohort", "label"]]), s.table.cohort.loc[clin.index]
    phi.to_parquet(run.dir / "data_types.parquet")
    clin.to_parquet(run.dir / "clinical.parquet")
    names = [m.value for m in MODALITIES]
    share = pd.DataFrame([{"hospital": c, "data type": m, "patients with it": int(g[m].notna().sum()), "mean size": float(g[m].abs().mean()),
                           "share of the total": float(g[m].abs().sum() / g[names].abs().sum().sum()),
                           "points to the true class": float((np.sign(g[m].dropna()) == np.where(g.label[g[m].notna()] == 1, 1, -1)).mean())}
                          for c, g in phi.groupby("cohort") for m in names if g[m].notna().any()])
    var = pd.DataFrame([{"hospital": c, "variable": v, "mean size": float(g[v].abs().mean())} for c, g in clin.groupby(co) for v in clin]).sort_values(["hospital", "mean size"], ascending=[True, False])
    saved = pd.read_parquet(s.out / "fusion" / "primary.parquet").query("repeat == 0 and set == 'test'").set_index("key").logit
    gap = float((phi.logit - saved).abs().max())
    if gap > 1e-3:
        raise RuntimeError(f"the registered model was not reproduced (largest difference {gap:.4f})")
    fold_of = {k: f.fold for f in s.folds if f.repeat == 0 for k in sorted(f.test)}
    cam = ctfm_maps(s, fold_of)
    cam.to_parquet(run.dir / "ctfm_maps.parquet")
    maps = cam.groupby("classifier").agg(patients=("key", "size"), on_tumour=("on_tumour", "mean"), by_chance=("by_chance", "mean"), peak_hit=("peak_hit", "mean"), peak_by_chance=("peak_by_chance", "mean")).reset_index()
    text = [f"# What drove the predictions: {cfg.task}", "", "**Exploratory**, added after the main results were known. Test patients of repeat 0. Generated by `experiments/03_prediction/attribution.py`.", "",
            "These numbers describe the model, not the disease. They do not show that a prediction is right.", "", "## Share of each data type (exact Shapley values)", "",
            "The registered fusion model, asked with every combination of data types hidden. Unit: log-odds.", "", markdown(share), "",
            "## Clinical variables (exact SHAP values of the logistic model)", "", markdown(var), "", "## Where the frozen CT encoder looks", "",
            "Activation maps of CT-FM with the image-only classifier, compared with the tumour outline. Columns as in [the CNN report](cnn.md).", "", markdown(maps)]
    (ROOT / "docs" / "results" / cfg.task / "attribution.md").write_text("\n".join(text) + "\n")
    run.finish({"data_types": share.to_dict("records"), "clinical": var.to_dict("records"), "maps": maps.to_dict("records"), "largest_difference_from_saved_run": gap})
    print("\n".join(text))
