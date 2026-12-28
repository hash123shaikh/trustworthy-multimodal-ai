"""Tumour outlines for the CT viewer of the app: `python experiments/07_app/outlines.py`. For display only; the prediction model never sees them.

The outlines come with Lung1 and Radiogenomics; Lung3 has none. Written to `cache/outlines.json`: for each scan, the slices to show and the lines on them.
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from tmai.config import ROOT, load_config

SLICES = 28


def shown(depth: int, area: np.ndarray | None = None) -> tuple[list[int], int | None]:
    """Slices from top to bottom of the chest. The nearest one is exchanged for the slice where the tumour is largest."""
    z = np.linspace(depth - 1, 0, SLICES).round().astype(int)
    if area is None or not area.any():
        return z.tolist(), None
    at = int(np.abs(z - area.argmax()).argmin())
    z[at] = area.argmax()
    return z.tolist(), at


def lines(mask: np.ndarray) -> list[list[float]]:
    """Closed lines around one slice of the tumour, as x, y, x, y in pixels of the shown picture."""
    from contourpy import contour_generator
    out = []
    for c in contour_generator(z=np.pad(mask, 1)).lines(0.5):
        if len(c) >= 4:
            out.append([round(float(v), 1) for v in (c - 0.5).ravel()])  # -1 for the padding, +0.5 for the middle of a pixel
    return out


def outline(job) -> tuple[str, dict | str]:
    import torch

    from tmai.data.images import crop_mask, preprocess_ct
    torch.set_num_threads(2)
    key, ct, gtv, cfg, saved = job
    info = {}
    shape = tuple(preprocess_ct(ct, cfg, info).shape)
    if shape[1:] != np.load(saved, mmap_mode="r").shape[1:]:
        return key, "scan differs from the prepared one"
    try:
        m = crop_mask(gtv, info["box"], cfg)
    except RuntimeError as e:
        return key, f"unreadable: {type(e).__name__}"
    if tuple(m.shape) != shape:
        return key, "outline has another size than the scan"
    m = m[0].numpy()
    z, at = shown(shape[1], (m > 0.5).sum((1, 2)))
    if at is None:
        return key, "outline is empty"
    return key, {"slices": z, "at": at, "lines": {i: c for i, k in enumerate(z) if (c := lines(m[k]))}}


if __name__ == "__main__":
    from tmai.pipeline import load_study
    jobs, why = {}, {}
    for task in ("histology", "egfr"):
        cfg = load_config(ROOT / "experiments" / "configs" / f"{task}.yaml")
        c = load_study(cfg).cohort
        ix = pd.read_csv(cfg.ready_dir / "image_index.csv").set_index("patient_id").gtv_path.dropna()
        for key, path in c.ct_paths.items():
            saved = cfg.cache_dir / f"ct_{cfg.image.sha256()[:10]}" / f"{key}.npy"
            if c.patient_ids[key] in ix.index and saved.exists():
                jobs[key] = (key, cfg.ready_dir / path, cfg.ready_dir / ix[c.patient_ids[key]], cfg.image, saved)
    out = {}
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        for key, r in pool.map(outline, jobs.values(), chunksize=2):
            if isinstance(r, str):
                why[r] = why.get(r, 0) + 1
            else:
                out[key] = r
    (ROOT / "cache" / "outlines.json").write_text(json.dumps(out, separators=(",", ":")))
    print("OUTLINES", len(out), "of", len(jobs), "| not usable:", why)
