"""Frozen encoders: CT-FM for images, MedCPT for templated readings. Also stores scan thumbnails for the duplicate check."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from tmai.config import load_config
from tmai.data.audit import thumbnail
from tmai.data.images import cache_path, cached_ct, shows_chest
from tmai.pipeline import features_file, load_study, reading_texts


def images(study, cfg, wait):
    import time

    from lighter_zoo import SegResEncoder
    model = SegResEncoder.from_pretrained("project-lighter/ct_fm_feature_extractor").cuda().eval()
    out, part = features_file(cfg, "image"), cfg.cache_dir / "image_parts"
    part.mkdir(exist_ok=True)
    keys = sorted(study.cohort.ct_paths)
    tag = cfg.image.sha256()[:10]
    for i, k in enumerate(keys):
        f = part / f"{k}_{tag}.npz"
        if f.exists():
            continue
        while wait and not cache_path(k, cfg.image, cfg.cache_dir).exists():
            time.sleep(5)
        x = cached_ct(k, cfg.ready_dir / study.cohort.ct_paths[k], cfg.image, cfg.cache_dir)
        with torch.no_grad(), torch.autocast("cuda", torch.float16):
            z = model(x[None].cuda())[-1].float().mean((2, 3, 4))[0].cpu().numpy()
        if not np.isfinite(z).all():
            raise RuntimeError(f"non-finite features for {k}")
        np.savez(f, z=z, thumb=thumbnail(x), chest=shows_chest(x, cfg.image))
        if i % 50 == 0:
            print(i, len(keys), x.shape, f"{torch.cuda.max_memory_allocated() / 2**30:.1f} GiB", flush=True)
    chest = [k for k in keys if np.load(part / f"{k}_{tag}.npz")["chest"]]
    print("no chest CT, treated as missing:", sorted(set(keys) - set(chest)))
    new = pd.DataFrame({k: np.load(part / f"{k}_{tag}.npz")["z"] for k in chest}).T
    new.columns = [f"f{i}" for i in range(new.shape[1])]
    if out.exists():  # several tasks share one file
        old = pd.read_parquet(out)
        new = pd.concat([old[~old.index.isin(new.index)], new])
    new.to_parquet(out)
    print("IMAGES", new.shape, flush=True)


def text(study, cfg):
    from tmai.retrieval.index import MedCPT
    t = reading_texts(study)
    keys = sorted(t)
    z = MedCPT("article")([["Chest CT reading", t[k]] for k in keys])
    out, new = features_file(cfg, "text"), pd.DataFrame(z, index=keys, columns=[f"f{i}" for i in range(z.shape[1])])
    if out.exists():
        old = pd.read_parquet(out)
        new = pd.concat([old[~old.index.isin(new.index)], new])
    new.to_parquet(out)
    print("TEXT", new.shape, flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--only", choices=["image", "text"])
    a.add_argument("--wait", action="store_true", help="wait for prepare_images to produce each file")
    a = a.parse_args()
    cfg = load_config(a.config)
    s = load_study(cfg)
    if a.only != "text":
        images(s, cfg, a.wait)
    if a.only != "image":
        text(s, cfg)
