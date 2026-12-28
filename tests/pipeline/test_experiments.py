import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path[:0] = [str(d) for d in (Path(__file__).parents[2] / "experiments").glob("0*")]
from selective import score, summarise, verdict  # noqa: E402

from tmai.config import DataConfig  # noqa: E402
from tmai.data.cohort import build_cohort  # noqa: E402
from tmai.data.splits import make_splits  # noqa: E402
from tmai.models.tabular import RawFeatures  # noqa: E402
from tmai.pipeline import Study, add_audit, run_fold  # noqa: E402
from tmai.uncertainty.selectors import SELECTORS, Selector  # noqa: E402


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


def external_case(seed=0, n=60):
    """Synthetic patients only."""
    from external import add_risks, average
    dev = fake(True, 400, seed).assign(cohort=lambda d: np.where(np.arange(len(d)) % 2, "lung1", "radiogenomics"), pred=1)
    scores = score(dev, 0)
    rng = np.random.default_rng(seed)
    parts = pd.concat([pd.DataFrame({"fold": f, "key": [f"e{i}" for i in range(n)], "p": rng.uniform(.05, .95, n), "late_p": rng.random(n), "set0": True, "set1": True})
                       for f in range(5)], ignore_index=True)
    parts["pred"] = (parts.p >= .5).astype(int)
    for c in ("disagreement", "case_agreement", "literature_margin", "supported_fraction"):
        parts[c] = rng.normal(size=len(parts))
    parts["confidence"] = np.maximum(parts.p, 1 - parts.p)
    m = average(parts)
    thr = {k: float(scores[f"risk:{k}"].quantile(.8)) for k in SELECTORS}
    return add_risks(m, parts, dev, thr), parts, dev, scores, thr


def test_external_risk_is_scored_per_pipeline_then_averaged():
    m, parts, dev, _, thr = external_case()
    k, want, rate = "e3", [], []
    final = m.set_index("key").pred[k]
    for f in range(5):
        row = parts[(parts.fold == f) & (parts.key == k)]
        own = Selector(("confidence",)).fit(dev[(dev.fold == f) & (dev.set == "calib")]).risk(row)[0]
        want.append(own if row.pred.item() == final else 1 - own)
        rate.append(own > thr["confidence"])
    got = m.set_index("key").loc[k]
    assert got["risk:confidence"] == pytest.approx(np.mean(want)) and got["abstain:confidence"] == pytest.approx(np.mean(rate))


def test_identical_pipelines_abstain_like_development():
    from external import add_risks, average
    _, _, dev, scores, thr = external_case()
    one = dev[(dev.fold == 0) & (dev.set == "test")].assign(p=.8, late_p=.5, set0=True, set1=True)
    m = add_risks(average(one), one, dev, thr)
    assert m["abstain:joint"].mean() == pytest.approx((scores[scores.fold == 0]["risk:joint"] > thr["joint"]).mean())


def test_external_report_runs_and_has_a_comparator():
    from external import report
    m, _, _, scores, thr = external_case()
    rng = np.random.default_rng(1)
    m["role"] = np.where(np.arange(len(m)) < 40, "external", "out_of_class")
    m["cohort"] = np.where(m.role == "external", "lung3", "lung1")
    m["label"] = np.where(m.role == "external", rng.integers(0, 2, len(m)), np.nan)
    m["error"] = np.where(m.role == "external", (m.pred != m.label).astype(float), np.nan)
    text, metrics = report(m, scores, thr, {"commit": "abc"}, "histology")
    assert "H1" in text and "comparator" in text and len(metrics["conformal"]) == 2 and "nan" not in text.lower()
