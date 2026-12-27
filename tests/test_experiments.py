import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "experiments"))
from selective import score, summarise, verdict  # noqa: E402

from tmai.config import DataConfig  # noqa: E402
from tmai.data.cohort import build_cohort  # noqa: E402
from tmai.data.splits import make_splits  # noqa: E402
from tmai.models.tabular import RawFeatures  # noqa: E402
from tmai.pipeline import Study, add_audit, run_fold  # noqa: E402


def fake(useful, n=400, seed=0):
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({"key": [f"k{i}" for i in range(2 * n)], "fold": np.tile(np.arange(5), 2 * n // 5), "set": ["calib"] * n + ["test"] * n,
                      "label": rng.integers(0, 2, 2 * n), "stratum": rng.choice(["rare", "common"], 2 * n, p=[.2, .8])})
    d["error"] = (rng.random(2 * n) < .3).astype(float)
    for c in ("confidence", "disagreement", "case_agreement", "literature_margin", "supported_fraction"):
        d[c] = rng.normal(size=2 * n)
    d["confidence"] -= .5 * d.error
    if useful:
        d["case_agreement"] -= 1.5 * d.error
    return d


def test_joint_wins_only_when_evidence_is_informative():
    _, good = summarise(score(fake(True), 0), 300)
    _, null = summarise(score(fake(False), 0), 300)
    assert verdict(good).startswith("H1 MET") and "NOT MET" in verdict(null)


def test_run_fold_is_reproducible_and_scores_everyone(clinical):
    c = build_cohort(clinical, "histology")
    rng = np.random.default_rng(0)
    img = pd.DataFrame(rng.normal(size=(len(c.table), 40)) + c.table.label.astype(float).to_numpy()[:, None], index=c.table.key)
    s = Study(DataConfig(task="histology"), c, RawFeatures.build(c, image=img), make_splits(c, 1, n_repeats=1), {})
    ext = list(c.role("external").key)
    a, b = (run_fold(s, s.folds[0], extra=ext, seeds=2) for _ in range(2))
    pd.testing.assert_frame_equal(a, b)
    assert set(a[a.set == "test"].key) == s.folds[0].test and set(a[a.set == "extra"].key) == set(ext)
    assert add_audit(s, a).error.notna().all() and a.case_agreement.between(0, 1).all()
    assert a[a.set == "test"].p.between(0, 1).all()


def test_permuted_labels_give_chance(clinical):
    from tmai.evaluation.metrics import auroc
    c = build_cohort(clinical, "histology")
    t = c.table.set_index("key")
    rng = np.random.default_rng(1)
    img = pd.DataFrame(rng.normal(size=(len(t), 40)), index=t.index)
    s = Study(DataConfig(task="histology"), c, RawFeatures.build(c, image=img), make_splits(c, 1, n_repeats=1), {})
    d = add_audit(s, pd.concat([run_fold(s, f, seeds=1) for f in s.folds])).query("set == 'test' and cohort == 'lung1'")
    assert auroc(d.label.astype(int), d.p) == pytest.approx(.5, abs=.2)
