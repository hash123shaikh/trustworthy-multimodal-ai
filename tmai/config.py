"""Validated experiment configuration. Unknown fields are errors."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

ROOT = Path(__file__).resolve().parents[1]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    def sha256(self) -> str:
        return hashlib.sha256(json.dumps(self.model_dump(mode="json"), sort_keys=True).encode()).hexdigest()


class ImageConfig(_Strict):
    """Defaults follow the CT-FM model card: SPL axes, HU [-1024, 2048] scaled to [0, 1]."""
    spacing_mm: tuple[float, float, float] = (3.0, 1.0, 1.0)  # S, P, L
    hu_min: float = -1024.0
    hu_max: float = 2048.0
    crop: Literal["lung", "body"] = "lung"
    margin_mm: float = 10.0
    version: int = 3  # raise when the preprocessing code changes, so old caches are not reused


class DataConfig(_Strict):
    task: Literal["histology", "egfr"]
    seed: int = 20261227
    n_folds: int = 5
    n_repeats: int = 5
    calib_fraction: float = 0.2
    ready_dir: Path = Path("/mnt/data2/NSCLC_ready")
    aim_zip: Path = Path("/mnt/data2/NSCLC-Radiogenomics/clinical/AIM_files_updated-11-10-2020.zip")
    external_dir: Path = ROOT / "external"
    cache_dir: Path = ROOT / "cache"
    image: ImageConfig = ImageConfig()


def load_config(path: Path) -> DataConfig:
    return DataConfig(**(yaml.safe_load(Path(path).read_text()) or {}))
