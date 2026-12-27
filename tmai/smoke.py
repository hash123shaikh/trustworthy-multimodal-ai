"""Check the parts of the environment that depend on this machine."""
import sys

import numpy as np
import torch


def conv():
    x = torch.randn(1, 1, 32, 32, 32, device="cuda", dtype=torch.float16)
    assert torch.isfinite(torch.nn.Conv3d(1, 4, 3).cuda().half()(x)).all()


def quant():
    import bitsandbytes as bnb
    m = bnb.nn.Linear4bit(64, 8, compute_dtype=torch.float16).cuda()
    assert torch.isfinite(m(torch.randn(2, 64, device="cuda", dtype=torch.float16))).all()


def search():
    import faiss
    x = np.random.default_rng(0).normal(size=(50, 8)).astype("float32")
    ix = faiss.IndexFlatIP(8)
    faiss.normalize_L2(x)
    ix.add(x)
    assert (ix.search(x, 1)[1][:, 0] == np.arange(50)).all()


if __name__ == "__main__":
    bad = 0
    for f in (conv, quant, search):
        try:
            f()
            print("PASS", f.__name__)
        except Exception as e:  # report every check, then fail
            bad += 1
            print("FAIL", f.__name__, repr(e)[:300])
    sys.exit(bool(bad))
