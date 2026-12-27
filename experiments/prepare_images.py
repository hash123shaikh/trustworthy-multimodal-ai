"""Preprocess every CT once. Resumable. Failures are listed, never skipped silently."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from pathlib import Path

import torch

from tmai.config import load_config
from tmai.data.cohort import build_cohort, load_clinical
from tmai.data.images import cache_path, cached_ct


def one(key, path, cfg):
    torch.set_num_threads(1)
    try:
        return key, list(cached_ct(key, path, cfg.image, cfg.cache_dir).shape), None
    except Exception as e:
        return key, None, str(e)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", type=Path, required=True)
    a.add_argument("--workers", type=int, default=6)
    a = a.parse_args()
    cfg = load_config(a.config)
    c = build_cohort(load_clinical(cfg), cfg.task)
    todo = [(k, cfg.ready_dir / p) for k, p in sorted(c.ct_paths.items()) if not cache_path(k, cfg.image, cfg.cache_dir).exists()]
    print(f"{len(c.ct_paths)} CTs, {len(todo)} to do", flush=True)
    bad, shapes = {}, {}
    with ProcessPoolExecutor(a.workers, mp_context=get_context("spawn")) as ex:
        for i, f in enumerate(as_completed([ex.submit(one, k, p, cfg) for k, p in todo]), 1):
            k, s, e = f.result()
            (bad if e else shapes)[k] = e or s
            if i % 25 == 0 or e:
                print(i, "FAILED " + e if e else "ok", flush=True)
    log = cfg.cache_dir / f"prepare_{cfg.task}.json"
    log.write_text(json.dumps({"failed": bad, "new_shapes": shapes}))
    print("PREPARED", len(shapes), "failed", len(bad), flush=True)
    raise SystemExit(bool(bad))
