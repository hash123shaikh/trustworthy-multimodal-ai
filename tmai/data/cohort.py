"""Labels, exclusions, allowlisted clinical features and rare/common strata."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
import pandas as pd

from tmai.types import sample_key

Task = Literal["histology", "egfr"]

# Allowlist: a column not named here can never become a feature.
CLINICAL_FEATURES: dict[str, tuple[str, ...]] = {
    "histology": ("age", "sex", "t", "n"),
    "egfr": ("age", "sex", "t", "n", "smoking", "pack_years"),
}
LABEL_NAMES = {"histology": ("squamous cell carcinoma", "adenocarcinoma"),
               "egfr": ("EGFR wild type", "EGFR mutant")}
_SMOKING = {"nonsmoker": 0.0, "former": 1.0, "current": 2.0}


@dataclass
class Cohort:
    task: Task
    table: pd.DataFrame                      # key, cohort, role, label, stratum + features
    exclusions: dict[str, int]
    notes: dict[str, int]
    patient_ids: dict[str, str] = field(repr=False)  # key -> patient_id, for file joins only
    ct_paths: dict[str, str] = field(repr=False)

    @property
    def features(self) -> tuple[str, ...]:
        return CLINICAL_FEATURES[self.task]

    def role(self, name: str) -> pd.DataFrame:
        return self.table[self.table.role == name]


def _stage(value: object, letter: str, top: int, notes: Counter) -> float:
    """'T2a' and 'T2' both give 2: the suffix is only used by one hospital."""
    if not isinstance(value, str) or not value.strip():
        return np.nan
    m = re.fullmatch(rf"[pc]?{letter}([0-{top}])[a-c]?", value.strip(), re.I)  # "PT2" is pathological T2
    if not m or (letter == "T" and m[1] == "0"):
        notes[f"{letter.lower()}_stage_unrecognised:{value.strip()}"] += 1
        return np.nan
    return float(m[1])


def _label(row: pd.Series, task: Task) -> tuple[int | None, str | None, str | None]:
    """Return (label, role, exclusion reason)."""
    if task == "egfr":
        if row.dataset != "radiogenomics":
            return None, None, "no EGFR data in this cohort"
        if row.egfr not in ("Mutant", "Wildtype"):
            return None, None, "EGFR unknown"
        return int(row.egfr == "Mutant"), "dev", None
    if row.dataset not in ("lung1", "radiogenomics", "lung3"):
        return None, None, "cohort without usable histology"
    if row.histology == "large_cell":
        return None, "out_of_class", None
    if row.histology not in ("adenocarcinoma", "squamous"):
        return None, None, "histology missing or not specified"
    return int(row.histology == "adenocarcinoma"), "external" if row.dataset == "lung3" else "dev", None


def _stratum(task: Task, cohort: str, label: int | None) -> str:
    if label is None:
        return "out_of_class"
    if task == "egfr":
        return "rare" if label == 1 else "common"
    return "rare" if (cohort, label) in {("radiogenomics", 0), ("lung1", 1)} else "common"


def build_cohort(clinical: pd.DataFrame, task: Task) -> Cohort:
    if clinical.patient_id.duplicated().any():
        raise ValueError("duplicate patient_id in the clinical table")
    rows, excluded, notes, ids, paths = [], Counter(), Counter(), {}, {}
    for _, r in clinical.iterrows():
        label, role, why = _label(r, task)
        if why is None and str(r.has_ct) != "True":
            why = "no CT"
        if why:
            excluded[why] += 1
            continue
        key = sample_key(r.patient_id)
        ids[key], paths[key] = r.patient_id, r.ct_path
        f = {"age": pd.to_numeric(r.age, errors="coerce"),
             "sex": {"male": 1.0, "female": 0.0}.get(r.sex, np.nan),
             "t": _stage(r.t_stage, "T", 4, notes), "n": _stage(r.n_stage, "N", 3, notes)}
        if task == "egfr":
            f |= {"smoking": _SMOKING.get(r.smoking_status, np.nan),
                  "pack_years": pd.to_numeric(r.pack_years, errors="coerce")}
        rows.append({"key": key, "cohort": r.dataset, "role": role, "label": label,
                     "stratum": _stratum(task, r.dataset, label), **f})
    cols = ["key", "cohort", "role", "label", "stratum", *CLINICAL_FEATURES[task]]
    table = pd.DataFrame(rows, columns=cols).sort_values("key", ignore_index=True)
    table["label"] = table["label"].astype("Int64")
    return Cohort(task, table, dict(excluded), dict(notes), ids, paths)


def load_clinical(cfg) -> pd.DataFrame:
    return pd.read_csv(cfg.ready_dir / "clinical_harmonized.csv", dtype={"has_ct": str}, low_memory=False)
