"""CT preprocessing: the same steps for every cohort, with no tumour mask."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from monai.transforms import Orientation
from scipy import ndimage

from tmai.config import ImageConfig


class CTReadError(RuntimeError):
    pass


def _load(path: Path) -> tuple[torch.Tensor, np.ndarray]:
    """Volume (1, S, P, L) in HU and its spacing in mm."""
    import nibabel as nib
    from monai.data import MetaTensor
    try:
        img = nib.load(path)
        vol = np.asarray(img.dataobj, dtype=np.float32)
        affine = torch.as_tensor(img.affine, dtype=torch.float64)
    except Exception as e:
        raise CTReadError(f"cannot read CT {path}: {e}") from e
    if vol.ndim != 3 or not np.isfinite(vol).all() or np.ptp(vol) == 0:
        raise CTReadError(f"CT is empty, not 3D or not finite: {path}")
    x = Orientation(axcodes="SPL")(MetaTensor(torch.from_numpy(vol)[None], affine=affine))
    return x.as_tensor(), np.linalg.norm(np.asarray(x.affine)[:3, :3], axis=0)


def _resample(x: torch.Tensor, spacing: np.ndarray, target: tuple[float, ...]) -> torch.Tensor:
    """Average when shrinking (so thin slices do not alias), interpolate when enlarging."""
    size = [max(1, round(n * s / t)) for n, s, t in zip(x.shape[1:], spacing, target)]
    down = [min(a, b) for a, b in zip(size, x.shape[1:])]
    y = F.adaptive_avg_pool3d(x[None], down)
    if down != size:
        y = F.interpolate(y, size=size, mode="trilinear", align_corners=False)
    return y[0]


def _box(mask: np.ndarray) -> tuple[slice, ...]:
    return tuple(slice(int(a.min()), int(a.max()) + 1) for a in np.nonzero(mask))


def lung_box(hu: np.ndarray, spacing: tuple[float, ...]) -> tuple[slice, ...] | None:
    """Bounding box of large air regions that do not touch the in-plane border."""
    lab, n = ndimage.label(hu < -400)
    if n == 0:
        return None
    edge = np.unique(np.concatenate([lab[:, [0, -1], :].ravel(), lab[:, :, [0, -1]].ravel()]))
    vol = np.bincount(lab.ravel()) * float(np.prod(spacing)) / 1000  # mL
    vol[0] = 0
    vol[edge] = 0
    keep = np.flatnonzero(vol >= max(200.0, 0.1 * vol.max()))
    return _box(np.isin(lab, keep)) if len(keep) else None


def preprocess_ct(path: Path, cfg: ImageConfig, info: dict | None = None) -> torch.Tensor:
    """(1, S, P, L) float32 in [0, 1], cropped to the lungs (body if no lungs are found)."""
    raw, spacing = _load(Path(path))
    x = _resample(raw, spacing, cfg.spacing_mm)
    coarse = F.avg_pool3d(x[None], (1, 3, 3), ceil_mode=True)[0, 0].numpy()
    scale = (1, 3, 3)
    box = lung_box(coarse, tuple(s * k for s, k in zip(cfg.spacing_mm, scale))) if cfg.crop == "lung" else None
    used = "lung" if box else "body"
    if box is None:
        body = coarse > -300
        if not body.any():
            raise CTReadError(f"no body found in {path}")
        box = _box(body)
    pad = [round(cfg.margin_mm / s) for s in cfg.spacing_mm]
    crop = tuple(slice(max(0, b.start * k - p), min(n, b.stop * k + p))
                 for b, k, p, n in zip(box, scale, pad, x.shape[1:]))
    if info is not None:
        info.update(crop=used, shape=[c.stop - c.start for c in crop])
    return ((x[(slice(None), *crop)] - cfg.hu_min) / (cfg.hu_max - cfg.hu_min)).clamp(0, 1).contiguous()


def cache_path(key: str, cfg: ImageConfig, cache: Path) -> Path:
    return Path(cache) / f"ct_{cfg.sha256()[:10]}" / f"{key}.npy"


def cached_ct(key: str, path: Path, cfg: ImageConfig, cache: Path) -> torch.Tensor:
    p = cache_path(key, cfg, cache)
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        with open(tmp, "wb") as f:
            np.save(f, preprocess_ct(path, cfg).numpy().astype(np.float16))
        tmp.rename(p)
    return torch.from_numpy(np.load(p).astype(np.float32))
