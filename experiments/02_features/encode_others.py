"""Exploratory: vectors from other frozen encoders, for the development patients of both tasks. Lung3 is never read."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from tmai.config import ROOT, load_config
from tmai.data.images import cached_ct
from tmai.models.encoders import IMAGE, TEXT, ImageEncoder, TextEncoder
from tmai.pipeline import load_study, reading_texts
from tmai.types import Modality


def frame(rows: dict) -> pd.DataFrame:
    d = pd.DataFrame(rows).T
    d.columns = [f"f{i}" for i in range(d.shape[1])]
    return d


if __name__ == "__main__":
    ct, texts = {}, {}
    for task in ("histology", "egfr"):
        s = load_study(load_config(ROOT / "experiments" / "configs" / f"{task}.yaml"))
        dev = set(s.cohort.role("dev").key)
        ct |= {k: (s, k) for k in s.raw.frames[Modality.IMAGE].index if k in dev}
        texts |= {k: t for k, t in reading_texts(s).items() if k in dev}
    cfg, tag = s.cfg, s.cfg.image.sha256()[:10]
    todo = {n: ImageEncoder(n) for n in IMAGE if not (cfg.cache_dir / f"image_{n}_{tag}.parquet").exists()}
    rows = {n: {} for n in todo}
    with ThreadPoolExecutor(6) as ex:
        load = ex.map(lambda a: cached_ct(a[1], a[0].cfg.ready_dir / a[0].cohort.ct_paths[a[1]], cfg.image, cfg.cache_dir), ct.values() if todo else ())
        for k, x in zip(ct, load):
            for n, f in todo.items():
                rows[n][k] = f(x)
    for n, r in rows.items():
        d = frame(r)
        if not np.isfinite(d.to_numpy()).all():
            raise RuntimeError(f"non-finite features from {n}")
        d.to_parquet(cfg.cache_dir / f"image_{n}_{tag}.parquet")
        print("IMAGES", n, d.shape, flush=True)
    for n in TEXT:
        if not (f := cfg.cache_dir / f"text_{n}.parquet").exists():
            keys = sorted(texts)
            d = frame(dict(zip(keys, TextEncoder(n)([texts[k] for k in keys]))))
            d.to_parquet(f)
            print("TEXT", n, d.shape, flush=True)
