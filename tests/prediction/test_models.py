from itertools import product

import numpy as np
import pandas as pd
import pytest
import torch

from tmai.data.cohort import build_cohort
from tmai.data.dataset import Batch
from tmai.data.splits import make_splits
from tmai.evaluation.metrics import auroc
from tmai.fusion.attention import AttentionFusion, ensemble_logits, train_fusion
from tmai.fusion.late import late_fusion
from tmai.models.baselines import design_hospital, design_modality, out_of_fold, patient_mean
from tmai.models.tabular import FoldFeatures, RawFeatures, balance_weights
from tmai.types import MODALITIES, Modality
from tmai.uncertainty.calibration import ClassConditionalConformal, Temperature, sigmoid
from tmai.uncertainty.selectors import SELECTORS, Selector

DIMS = {Modality.IMAGE: 6, Modality.TEXT: 5, Modality.GENOMIC: 4, Modality.CLINICAL: 3}


def batch(n=8, present=None, seed=0):
    g = torch.Generator().manual_seed(seed)
    p = torch.ones(n, 4, dtype=torch.bool) if present is None else present
    x = {m: torch.where(p[:, [i]], torch.randn(n, d, generator=g), torch.nan) for i, (m, d) in enumerate(DIMS.items())}
    return Batch(x, p, torch.arange(n) % 2)


def test_all_15_modality_subsets():
    m = AttentionFusion(DIMS).eval()
    for bits in list(product([True, False], repeat=4))[:-1]:
        z, w = m(batch(3, torch.tensor([bits] * 3)))
        assert z.isfinite().all() and (w[:, ~torch.tensor(bits)] == 0).all()
    with pytest.raises(ValueError):
        m(batch(2, torch.zeros(2, 4, dtype=torch.bool)))


def test_absent_modality_cannot_change_output():
    m, p = AttentionFusion(DIMS).eval(), torch.tensor([[True, False, True, True]] * 4)
    a = batch(4, p)
    b = Batch({**a.inputs, Modality.TEXT: torch.full((4, 5), 1e6)}, p, a.label)
    assert torch.equal(m(a)[0], m(b)[0])


def test_overfits_eight_patients_and_is_reproducible():
    b = batch()
    kw = dict(weight=torch.ones(8), epochs=300, modality_dropout=0.0, weight_decay=0.0)
    a, c = train_fusion(b, DIMS, seed=1, **kw), train_fusion(b, DIMS, seed=1, **kw)
    z = ensemble_logits([a, c], b)
    assert torch.equal(z[0], z[1]) and ((z[0] > 0) == b.label.bool()).all()


@pytest.fixture
def setup(clinical):
    c = build_cohort(clinical, "histology")
    rng, k = np.random.default_rng(0), c.table.key
    y = c.table.label.astype(float).to_numpy()
    img = pd.DataFrame(rng.normal(size=(len(k), 40)) + y[:, None] * .5, index=k)
    txt = pd.DataFrame(rng.normal(size=(len(k), 20)), index=k)[(c.table.cohort == "radiogenomics").to_numpy()]
    return c, RawFeatures.build(c, image=img, text=txt), make_splits(c, 1, n_repeats=1)


def test_fold_features_ignore_test_patients(setup):
    c, raw, folds = setup
    f = folds[0]
    changed = RawFeatures({m: d.copy() for m, d in raw.frames.items()})
    changed.frames[Modality.IMAGE].loc[list(f.test | f.calib)] = 99.0
    a, b = FoldFeatures(raw, f.train), FoldFeatures(changed, f.train)
    tr = sorted(f.train)
    assert np.allclose(a.vectors[Modality.IMAGE].loc[tr], b.vectors[Modality.IMAGE].loc[tr])


def test_baselines(setup):
    c, raw, folds = setup
    img = patient_mean(out_of_fold(c, folds, design_modality(raw, Modality.IMAGE)), c)
    assert len(img) == 120 and auroc(img.label, img.p) > .75
    hosp = patient_mean(out_of_fold(c, folds, design_hospital(c)), c)
    assert auroc(hosp.label, hosp.p) > .65          # the shortcut exists in the pooled data
    bal = patient_mean(out_of_fold(c, folds, design_hospital(c), balanced=True), c)
    assert bal.p.std() < .05                        # and the weights remove it
    txt = patient_mean(out_of_fold(c, folds, design_modality(raw, Modality.TEXT)), c)
    assert set(txt.cohort) == {"radiogenomics"}


def test_late_fusion_handles_missing(setup):
    c, raw, folds = setup
    p = late_fusion(FoldFeatures(raw, folds[0].train), c.table.set_index("key"), folds[0].train, sorted(folds[0].test))
    assert p.notna().all() and p.between(0, 1).all()


def test_balance_weights():
    c, y = pd.Series(list("aaaabbbb")), pd.Series([1, 1, 1, 0, 1, 0, 0, 0])
    w = balance_weights(c, y)
    for g in "ab":
        assert np.average(y[c == g], weights=w[c == g]) == pytest.approx(.5)


def test_temperature_recovers_overconfidence():
    rng = np.random.default_rng(0)
    z = rng.normal(0, 1.5, 5000)
    y = rng.random(5000) < sigmoid(z)
    assert Temperature().fit(3 * z, y).t_ == pytest.approx(3, rel=.15)


def test_conformal_coverage_each_class():
    rng, cov = np.random.default_rng(0), {0: [], 1: []}
    for _ in range(300):
        y = (rng.random(260) < .2).astype(int)
        p = sigmoid(rng.normal((2 * y - 1) * .7, 1))
        s = ClassConditionalConformal(.1).fit(p[:160], y[:160]).sets(p[160:])
        for c in cov:
            cov[c] += [c in a for a, t in zip(s, y[160:]) if t == c]
    assert all(np.mean(v) > .885 for v in cov.values())


def test_conformal_reports_unreachable_alpha():
    c = ClassConditionalConformal(.1).fit([.1] * 20 + [.9] * 5, [0] * 20 + [1] * 5)
    assert c.reachable_ == {0: True, 1: False} and all(1 in s for s in c.sets([0.0, .5]))


def test_selector_learns_and_survives_no_errors():
    rng = np.random.default_rng(0)
    d = pd.DataFrame({s: rng.random(200) for s in SELECTORS["joint"]})
    d["error"] = (d.confidence < .3).astype(int)
    d.loc[:9, "literature_margin"] = np.nan
    assert auroc(d.error, Selector(SELECTORS["joint"]).fit(d).risk(d)) > .95
    assert np.ptp(Selector(("confidence",)).fit(d.assign(error=0)).risk(d)) == 0
