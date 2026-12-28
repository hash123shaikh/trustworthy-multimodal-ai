"""Exploratory: CNNs trained on the study's own patients, and Grad-CAM of the fine-tuned one. Development patients, repeat 0."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

from tmai.config import ROOT, load_config
from tmai.data.images import cached_ct, crop_mask, preprocess_ct
from tmai.evaluation import metrics as M
from tmai.evaluation.report import markdown
from tmai.evaluation.stats import bootstrap_ci
from tmai.explainability.attribution import class_map, map_agreement
from tmai.models.cnn import SliceResNet, SmallCNN3D, predict_cnn, train_cnn
from tmai.models.encoders import lung_slices, slice_rows, square
from tmai.models.tabular import FoldFeatures, balance_weights
from tmai.pipeline import load_study
from tmai.runs import start_run
from tmai.types import Modality
from tmai.uncertainty.calibration import Temperature

MODELS = {"3D CNN": "ct", "3D CNN + clinical": "ct", "ResNet-18, fine-tuned": "slices"}


def volume(x: torch.Tensor) -> torch.Tensor:
    return F.adaptive_avg_pool3d(x[None], (48, 96, 96))[0, 0]


def load_inputs(s, keys) -> dict[str, torch.Tensor]:
    def one(k):
        x = cached_ct(k, s.cfg.ready_dir / s.cohort.ct_paths[k], s.cfg.image, s.cfg.cache_dir)
        return volume(x).half(), lung_slices(x).half()
    with ThreadPoolExecutor(8) as ex:
        a, b = zip(*ex.map(one, keys))
    return {"ct": torch.stack(a), "slices": torch.stack(b)}


def outlines(s, keys) -> dict[str, torch.Tensor]:
    """Tumour share per cell of the 16 x 7 x 7 map, for patients whose outline fits the scan."""
    ix = pd.read_csv(s.cfg.ready_dir / "image_index.csv").set_index("patient_id").gtv_path.dropna()
    have = [k for k in keys if s.cohort.patient_ids[k] in ix.index]

    def one(k):
        info = {}
        x = preprocess_ct(s.cfg.ready_dir / s.cohort.ct_paths[k], s.cfg.image, info)
        try:
            m = crop_mask(s.cfg.ready_dir / ix[s.cohort.patient_ids[k]], info["box"], s.cfg.image)
        except RuntimeError:
            return None
        if m.shape != x.shape:
            return None
        return F.adaptive_avg_pool2d(square(m[0, slice_rows(m.shape[1])], 224), 7)
    with ThreadPoolExecutor(8) as ex:
        return {k: m for k, m in zip(have, ex.map(one, have)) if m is not None and float(m.sum()) > 0}


def cam_rows(model, x, keys, tumour, p, fold) -> list[dict]:
    torch.manual_seed(fold)
    weight, rows = model.head.weight[0].detach().float(), []
    chance = torch.randn_like(weight) * weight.std()  # a classifier that learned nothing, on the same network
    for i, k in enumerate(keys):
        if k in tumour:
            with torch.no_grad(), torch.autocast("cuda", torch.float16):
                maps = model.maps(x[[i]])[0].float().transpose(0, 1).cpu()
            for name, w in (("trained", weight), ("untrained classifier", chance)):
                rows.append({"key": k, "classifier": name, **map_agreement(class_map(maps, w.cpu(), int(p[i] >= 0.5)), tumour[k])})
    return rows


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--epochs", type=int, help="for a quick technical check only: nothing is written to docs/")
    a = a.parse_args()
    cfg = load_config(a.config)
    s = load_study(cfg)
    t, folds = s.table, [f for f in s.folds if f.repeat == 0]
    keys = [k for k in s.cohort.role("dev").key if k in s.raw.frames[Modality.IMAGE].index]
    at = {k: i for i, k in enumerate(keys)}
    x = {k: v.cuda() for k, v in load_inputs(s, keys).items()}
    tumour = outlines(s, keys)
    print(len(keys), "patients,", len(tumour), "with a usable outline", flush=True)
    out, cams = [], []
    for f in folds:
        tr, ca, te = (sorted(set(v) & set(keys)) for v in (f.train, f.calib, f.test))
        i = {n: torch.tensor([at[k] for k in v]).cuda() for n, v in (("tr", tr), ("ca", ca), ("te", te))}
        y = torch.tensor(t.label.loc[tr].to_numpy(np.float32)).cuda()
        w = torch.tensor(balance_weights(t.loc[tr].cohort, t.label.loc[tr]), dtype=torch.float32).cuda()
        c = FoldFeatures(s.raw, f.train).vectors[Modality.CLINICAL]
        c = torch.tensor(c.loc[keys].to_numpy(np.float32)).cuda()
        d = pd.DataFrame({"fold": f.fold, "key": te})
        for name, kind in MODELS.items():
            seed, clin = cfg.seed + 100 * f.fold, c if "clinical" in name else None
            torch.manual_seed(seed)
            model = (SliceResNet() if kind == "slices" else SmallCNN3D(c.shape[1] if clin is not None else 0)).cuda()
            train_cnn(model, x[kind][i["tr"]], y, w, None if clin is None else clin[i["tr"]], seed, a.epochs)
            z = {n: predict_cnn(model, x[kind][i[n]], None if clin is None else clin[i[n]]).numpy() for n in ("tr", "ca", "te")}
            d[f"p:{name}"] = Temperature().fit(z["ca"], t.label.loc[ca].to_numpy(int)).predict(z["te"])
            print(f.fold, name, "training AUROC", round(M.auroc(t.label.loc[tr].astype(int), z["tr"]), 3), flush=True)
            if kind == "slices":
                cams += cam_rows(model, x[kind][i["te"]], te, tumour, d[f"p:{name}"].to_numpy(), f.fold)
        out.append(d)
    d = pd.concat(out).set_index("key")
    d = d.join(pd.read_parquet(s.out / "fusion" / "primary.parquet").query("repeat == 0 and set == 'test'").set_index("key").p.rename("p:registered fusion")).join(t[["cohort", "label"]])
    y, co, ref, rows = d.label.to_numpy(int), d.cohort.to_numpy(str), d["p:registered fusion"].to_numpy(), []
    for n in ("registered fusion", *MODELS):
        p = d[f"p:{n}"].to_numpy()
        own = bootstrap_ci(lambda j: M.auroc_within(y[j], p[j], co[j]), len(y), 1000)
        diff = bootstrap_ci(lambda j: M.auroc_within(y[j], p[j], co[j]) - M.auroc_within(y[j], ref[j], co[j]), len(y), 1000)
        rows.append({"model": n, "patients": len(y), "AUROC within hospitals": own["estimate"], "low": own["low"], "high": own["high"], "difference": diff["estimate"],
                     "diff low": diff["low"], "diff high": diff["high"], **{f"AUROC {h}": M.auroc(y[co == h], p[co == h]) for h in np.unique(co)}, "brier": M.brier(y, p)})
    table, cam = pd.DataFrame(rows), pd.DataFrame(cams)
    maps = cam.groupby("classifier").agg(patients=("key", "size"), on_tumour=("on_tumour", "mean"), by_chance=("by_chance", "mean"), peak_hit=("peak_hit", "mean"), peak_by_chance=("peak_by_chance", "mean"))
    text = [f"# Trained CNNs: {cfg.task}", "", "**Exploratory**, added after the main results were known. Development patients with CT, repeat 0, out-of-fold, one seed, no tuning. "
            "Generated by `experiments/03_prediction/cnn.py`.", "", "The registered fusion also sees clinical data, readings and RNA. The CNNs see the CT, and one of them the clinical data.", "",
            markdown(table), "", "## Where the fine-tuned network looks (Grad-CAM)", "",
            "Maps of test patients, compared with the tumour outline. `on_tumour`: share of the map that lies on the tumour. `by_chance`: the share an even map would have. "
            "`peak_hit`: the strongest point touches the tumour. The untrained classifier has random weights on the same network: if it scores as well, the map shows the scan, not a reason.", "",
            markdown(maps.reset_index())]
    if a.epochs is None:
        run = start_run(cfg, s.out, "cnn")
        d.reset_index().to_parquet(run.dir / "patients.parquet")
        cam.to_parquet(run.dir / "gradcam.parquet")
        (ROOT / "docs" / "results" / cfg.task / "cnn.md").write_text("\n".join(text) + "\n")
        run.finish({"models": rows, "gradcam": maps.reset_index().to_dict("records")})
    print("\n".join(text))
