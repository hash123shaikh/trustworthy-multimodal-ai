import numpy as np
import pandas as pd
import pytest
import torch
from conftest import make_clinical

from tmai.config import DataConfig
from tmai.data.audit import FORBIDDEN, audit, find_near_duplicates, thumbnail
from tmai.data.cohort import build_cohort, load_clinical
from tmai.data.splits import Fold, make_splits


def test_t_substage_collapsed(clinical):
    clinical.loc[0, "t_stage"], clinical.loc[1, "t_stage"] = "T2a", "T2"
    c = build_cohort(clinical.iloc[:2], "histology")
    assert list(c.table.t) == [2.0, 2.0]


def test_unknown_stage_becomes_missing_and_counted(clinical):
    clinical.loc[0, "t_stage"], clinical.loc[1, "t_stage"] = "Tis", "Tx"
    c = build_cohort(clinical.iloc[:2], "histology")
    assert c.table.t.isna().all() and sum(c.notes.values()) == 2


@pytest.mark.parametrize("task", ["histology", "egfr"])
def test_forbidden_and_unlisted_columns_absent(clinical, task):
    clinical["brand_new"] = 1
    c = build_cohort(clinical, task)
    assert not (FORBIDDEN | {"brand_new"}) & set(c.table.columns)
    assert not [x for x in c.table.columns if "missing" in x]


@pytest.mark.parametrize("task", ["histology", "egfr"])
def test_every_patient_is_included_or_counted(clinical, task):
    clinical.loc[3, "has_ct"], clinical.loc[4, "histology"] = "False", np.nan
    c = build_cohort(clinical, task)
    assert len(c.table) + sum(c.exclusions.values()) == len(clinical)


def test_folds(clinical):
    c = build_cohort(clinical, "histology")
    folds = make_splits(c, seed=1)
    assert len(folds) == 25 and audit(c, folds).ok
    other = set(c.role("external").key) | set(c.role("out_of_class").key)
    t = c.table.set_index("key")
    pairs = set(zip(t.loc[t.role == "dev", "cohort"], t.loc[t.role == "dev", "label"]))
    for f in folds:
        assert not other & (f.train | f.calib | f.test)
        k = list(f.calib)
        assert set(zip(t.loc[k, "cohort"], t.loc[k, "label"])) == pairs


def test_row_order_does_not_change_splits(clinical):
    a = make_splits(build_cohort(clinical, "histology"), seed=1)
    b = make_splits(build_cohort(clinical.sample(frac=1, random_state=3), "histology"), seed=1)
    assert a == b and a != make_splits(build_cohort(clinical, "histology"), seed=2)


def test_audit_fails_on_planted_overlap(clinical):
    c = build_cohort(clinical, "histology")
    folds = make_splits(c, seed=1)
    f = folds[0]
    folds[0] = Fold(0, 0, f.train | {next(iter(f.test))}, f.calib, f.test)
    assert not audit(c, folds).ok


def test_audit_reports_modality_presence_vs_label(clinical):
    c = build_cohort(clinical, "histology")
    p = pd.DataFrame({"text": (c.table.cohort == "radiogenomics").values}, index=c.table.key)
    r = audit(c, make_splits(c, 1), p).presence_vs_label.set_index("cohort").loc["all dev"]
    assert r.positive_rate_if_present == pytest.approx(.8) and r.positive_rate_if_absent == pytest.approx(.25)


def test_near_duplicate_found_after_resampling_and_noise():
    g = torch.Generator().manual_seed(0)
    blobs = [torch.nn.functional.interpolate(torch.rand(1, 1, 6, 6, 6, generator=g), size=(60, 60, 60), mode="trilinear")[0, 0]
             for _ in range(3)]
    dup = torch.nn.functional.interpolate(blobs[0][None, None], size=(30, 80, 80), mode="trilinear")[0, 0]
    dup = dup + 0.02 * torch.randn(dup.shape, generator=g)
    th = np.stack([thumbnail(x) for x in [*blobs, dup]])
    assert [p[:2] for p in find_near_duplicates(list("abcd"), th)] == [("a", "d")]


@pytest.mark.realdata
def test_real_counts():
    df = load_clinical(DataConfig(task="histology"))
    h, e = build_cohort(df, "histology"), build_cohort(df, "egfr")
    n = h.table.groupby(["role", "cohort"]).size()
    assert n["dev", "lung1"] == 203 and n["dev", "radiogenomics"] == 207 and n["external", "lung3"] == 78
    assert (h.table.role == "out_of_class").sum() == 115
    assert len(e.table) == 172 and e.table.label.sum() == 43
    d = h.role("dev")
    assert ((d.cohort == "radiogenomics") & (d.stratum == "rare")).sum() == 35
    assert ((d.cohort == "lung1") & (d.stratum == "rare")).sum() == 51
    assert len(h.table) + sum(h.exclusions.values()) == len(df)
    for c in (h, e):
        assert audit(c, make_splits(c, 20261227)).ok
