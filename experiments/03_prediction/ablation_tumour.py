"""Planned ablation: CT-FM features of a box around the outlined tumour, against the whole lungs, on the same patients.
Needs tumour outlines, so it cannot be the main model: Lung3 has none."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from tmai.config import ROOT, load_config
from tmai.data.images import _load, _resample
from tmai.evaluation.report import by_group, markdown
from tmai.models.baselines import design_modality, out_of_fold, patient_mean
from tmai.models.tabular import RawFeatures
from tmai.pipeline import load_study
from tmai.types import Modality

SPACING, MARGIN_MM = (3.0, 1.0, 1.0), 15.0


def tumour_box(ct: Path, gtv: Path, cfg) -> torch.Tensor | None:
    raw, sp = _load(ct)
    m, _ = _load(gtv)
    if m.shape != raw.shape:
        return None
    idx = torch.nonzero(m[0] > 0.5)
    pad = [int(np.ceil(MARGIN_MM / s)) for s in sp]
    box = tuple(slice(max(0, int(idx[:, i].min()) - pad[i]), int(idx[:, i].max()) + 1 + pad[i]) for i in range(3))
    x = _resample(raw[(slice(None), *box)], sp, SPACING)
    return ((x - cfg.hu_min) / (cfg.hu_max - cfg.hu_min)).clamp(0, 1)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    cfg = load_config(a.parse_args().config)
    s = load_study(cfg)
    f = cfg.cache_dir / f"image_tumour_{cfg.task}.parquet"
    if not f.exists():
        from concurrent.futures import ThreadPoolExecutor

        from lighter_zoo import SegResEncoder
        model = SegResEncoder.from_pretrained("project-lighter/ct_fm_feature_extractor").cuda().eval()
        ix = pd.read_csv(cfg.ready_dir / "image_index.csv").set_index("patient_id").gtv_path.dropna()
        dev = [k for k in s.cohort.role("dev").key if k in s.cohort.ct_paths and s.cohort.patient_ids[k] in ix.index]
        rows, skipped = {}, []
        with ThreadPoolExecutor(6) as ex:
            for i, (k, x) in enumerate(zip(dev, ex.map(lambda k: tumour_box(cfg.ready_dir / s.cohort.ct_paths[k], cfg.ready_dir / ix[s.cohort.patient_ids[k]], cfg.image), dev))):
                if x is None:
                    skipped.append(k)
                    continue
                x = torch.nn.functional.pad(x, [p for n in reversed(x.shape[1:]) for p in (0, max(0, 32 - n))])  # five halvings need 32 voxels
                with torch.no_grad(), torch.autocast("cuda", torch.float16):
                    rows[k] = model(x[None].cuda())[-1].float().mean((2, 3, 4))[0].cpu().numpy()
                if i % 50 == 0:
                    print(i, len(dev), flush=True)
        print("skipped, outline does not match the scan:", len(skipped))
        d = pd.DataFrame(rows).T
        d.columns = [f"f{i}" for i in range(d.shape[1])]
        d.to_parquet(f)
    tum = pd.read_parquet(f)
    lung = s.raw.frames[Modality.IMAGE]
    both = tum.index.intersection(lung.index)
    out = []
    for name, x in (("whole lungs", lung.loc[both]), ("tumour box", tum.loc[both])):
        raw = RawFeatures({Modality.IMAGE: x})
        g = by_group(patient_mean(out_of_fold(s.cohort, s.folds, design_modality(raw, Modality.IMAGE), True), s.cohort), ("cohort",))
        g.insert(0, "CT input", name)
        out.append(g)
    t = pd.concat(out)[["CT input", "group", "n", "positive", "auroc", "auroc_low", "auroc_high"]]
    (ROOT / "docs" / "results" / cfg.task / "tumour_ablation.md").write_text(
        f"# CT input: whole lungs or tumour box ({cfg.task})\n\nSame patients, folds and logistic model. The tumour box needs a manual outline.\n\n{markdown(t)}\n")
    print(t.to_string(), "\nABLATION_DONE")
