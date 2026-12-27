"""Run directories: one config, one directory, one manifest."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

from tmai.config import ROOT, _Strict

_PACKAGES = ("torch", "monai", "transformers", "scikit-learn", "numpy", "pandas", "faiss-cpu")


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _git(*args: str) -> str:
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    return r.stdout.strip()


def _version(name: str) -> str | None:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


@dataclass
class Run:
    dir: Path
    manifest: dict

    def finish(self, metrics: dict) -> None:
        (self.dir / "metrics.json").write_text(json.dumps(metrics, indent=2, default=float))
        self.manifest["finished"] = time.strftime("%FT%T")
        (self.dir / "manifest.json").write_text(json.dumps(self.manifest, indent=2))


def start_run(cfg: _Strict, root: Path, name: str = "run", inputs: tuple[Path, ...] = ()) -> Run:
    """Create or re-enter a run. An existing directory made with another config is refused."""
    d, digest = Path(root) / name, cfg.sha256()
    old = d / "manifest.json"
    if d.exists() and any(d.iterdir()):
        if not old.exists() or json.loads(old.read_text())["config_sha256"] != digest:
            raise FileExistsError(f"{d} holds results from a different config")
    d.mkdir(parents=True, exist_ok=True)
    manifest = {
        "config": cfg.model_dump(mode="json"), "config_sha256": digest,
        "git_commit": _git("rev-parse", "HEAD"), "git_dirty": bool(_git("status", "--porcelain")),
        "seed": getattr(cfg, "seed", None), "python": sys.version.split()[0],
        "packages": {p: _version(p) for p in _PACKAGES},
        "input_sha256": {str(p): file_sha256(p) for p in inputs},
        "started": time.strftime("%FT%T"),
    }
    old.write_text(json.dumps(manifest, indent=2))
    return Run(d, manifest)
