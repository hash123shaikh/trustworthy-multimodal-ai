"""Stages of the study. Each reads files from earlier stages and writes to runs/<task>/."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from tmai.config import ROOT, DataConfig
from tmai.data.cohort import LABEL_NAMES, Cohort, build_cohort, load_clinical
from tmai.data.dataset import Batch, MultimodalDataset, collate
from tmai.data.expression import fetch_expression, load_expression
from tmai.data.readings import load_readings, render
from tmai.data.splits import Fold, make_splits
from tmai.fusion.attention import ensemble_logits, train_fusion
from tmai.fusion.late import late_fusion
from tmai.models.tabular import FoldFeatures, RawFeatures, balance_weights
from tmai.retrieval.cases import CaseIndex
from tmai.uncertainty.calibration import ClassConditionalConformal, Temperature, disagreement

SEEDS = 5
ALPHA = 0.1


@dataclass
class Study:
    cfg: DataConfig
    cohort: Cohort
    raw: RawFeatures
    folds: list[Fold]
    readings: dict      # key -> Reading

    @property
    def table(self) -> pd.DataFrame:
        return self.cohort.table.set_index("key")

    @property
    def out(self) -> Path:
        return ROOT / "runs" / self.cfg.task


def features_file(cfg: DataConfig, name: str) -> Path:
    return cfg.cache_dir / f"{name}.parquet" if name == "text" else cfg.cache_dir / f"{name}_{cfg.image.sha256()[:10]}.parquet"


def load_study(cfg: DataConfig) -> Study:
    cohort = build_cohort(load_clinical(cfg), cfg.task)
    key_of = {pid: k for k, pid in cohort.patient_ids.items()}
    readings = {key_of[p]: r for p, r in load_readings(cfg.aim_zip).items() if p in key_of}
    expr = load_expression(fetch_expression(cfg.external_dir))
    expr = expr.loc[[p for p in expr.index if p in key_of]].rename(index=key_of)
    frames = {n: pd.read_parquet(f) if (f := features_file(cfg, n)).exists() else None for n in ("image", "text")}
    raw = RawFeatures.build(cohort, image=frames["image"], text=frames["text"], genomic=expr)
    return Study(cfg, cohort, raw, make_splits(cohort, cfg.seed, cfg.n_folds, cfg.n_repeats, cfg.calib_fraction), readings)


def reading_texts(study: Study) -> dict[str, str]:
    return {k: render(r) for k, r in study.readings.items()}


def _batch(study: Study, ff: FoldFeatures, keys: list[str]) -> Batch:
    ds = MultimodalDataset(study.cohort, keys, ff.sources())
    return collate([ds[i] for i in range(len(ds))])


def run_fold(study: Study, fold: Fold, extra: list[str] = (), balanced: bool = True, seeds: int = SEEDS,
             modalities: set | None = None, labels: pd.Series | None = None) -> pd.DataFrame:
    """Train on `train`, calibrate on `calib`, and score calib, test and `extra` patients."""
    t = study.table
    y = (t.label if labels is None else labels)
    raw = study.raw if modalities is None else RawFeatures({m: f for m, f in study.raw.frames.items() if m in modalities})
    ff = FoldFeatures(raw, fold.train)
    covered = set().union(*(v.index for v in ff.vectors.values()))
    tr, ca, te = (sorted(s & covered) for s in (fold.train, fold.calib, fold.test))
    b = _batch(study, ff, tr)
    b.label = torch.tensor(y.loc[tr].to_numpy(int))
    w = balance_weights(t.loc[tr].cohort, y.loc[tr]) if balanced else np.ones(len(tr))
    models = [train_fusion(b, ff.dims, torch.tensor(w, dtype=torch.float32), seed=study.cfg.seed + 1000 * fold.repeat + 100 * fold.fold + s)
              for s in range(seeds)]
    keys = [*ca, *te, *[k for k in extra if k in covered]]
    z = ensemble_logits(models, _batch(study, ff, keys)).numpy()
    n, yc = len(ca), y.loc[ca].to_numpy(int)
    temp = Temperature().fit(z.mean(0)[:n], yc)
    p = temp.predict(z.mean(0))
    conf = ClassConditionalConformal(ALPHA).fit(p[:n], yc)
    pred = (p >= 0.5).astype(int)
    late = late_fusion(ff, t.assign(label=y), tr, keys, balanced)
    cases = CaseIndex(ff, y, tr)
    return pd.DataFrame({
        "repeat": fold.repeat, "fold": fold.fold, "key": keys,
        "set": ["calib"] * len(ca) + ["test"] * len(te) + ["extra"] * (len(keys) - len(ca) - len(te)),
        "p": p, "logit": z.mean(0), "temperature": temp.t_, "pred": pred, "confidence": np.maximum(p, 1 - p),
        "disagreement": disagreement(z), "set0": [0 in s for s in conf.sets(p)], "set1": [1 in s for s in conf.sets(p)],
        "reach0": conf.reachable_[0], "reach1": conf.reachable_[1], "late_p": late.loc[keys].to_numpy(),
        "case_agreement": [cases.agreement(k, c) if k in cases.x.index else np.nan for k, c in zip(keys, pred)]})


def add_audit(study: Study, df: pd.DataFrame) -> pd.DataFrame:
    t = study.table[["cohort", "stratum", "label", "role"]]
    out = df.merge(t, left_on="key", right_index=True, how="left")
    out["pattern"] = out.key.map(study.raw.pattern(out.key.unique()))
    known = out.label.notna()
    out["error"] = np.where(known, (out.pred != out.label.fillna(-1)).astype(float), np.nan)
    return out


def git_state() -> tuple[str, bool]:
    def g(*a):
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=True).stdout.strip()
    return g("rev-parse", "HEAD"), bool(g("status", "--porcelain"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=float))


def class_name(task: str, label: int) -> str:
    return LABEL_NAMES[task][label]
