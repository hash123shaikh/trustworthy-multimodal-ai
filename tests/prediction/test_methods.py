"""Fusion variants, calibration methods, uncertainty signals and statistics, on synthetic data."""
import sys

import numpy as np
import pandas as pd
import pytest
import torch
from sklearn.metrics import roc_auc_score

from tmai.config import ROOT
from tmai.data.dataset import Batch
from tmai.evaluation import metrics as M
from tmai.evaluation.stats import delong, mcnemar
from tmai.fusion.attention import dropout_logits, ensemble_logits, train_fusion
from tmai.fusion.variants import FUSIONS, ContrastiveFusion
from tmai.types import MODALITIES
from tmai.uncertainty.calibration import Isotonic, entropy, mutual_information
from tmai.uncertainty.shift import TrainingDistance


def make(n=80, seed=0):
    g = torch.Generator().manual_seed(seed)
    y = torch.arange(n) % 2
    present = torch.rand(n, 4, generator=g) > 0.4
    present[:, 3] = True
    x = {m: torch.where(present[:, [i]], torch.randn(n, 6, generator=g) + (y * 1.5 if i in (0, 3) else y * 0)[:, None], torch.nan) for i, m in enumerate(MODALITIES)}
    return Batch(x, present, y), {m: 6 for m in MODALITIES}


@pytest.mark.parametrize("name", FUSIONS)
def test_fusion_learns_and_ignores_absent_types(name):
    b, dims = make()
    m = train_fusion(b, dims, torch.ones(80), seed=1, epochs=60, kind=FUSIONS[name])
    new, _ = make(seed=5)
    z, w = m(new)
    assert roc_auc_score(new.label, z.detach()) > 0.8 and torch.isfinite(z).all()
    assert (w[~new.present].abs() < 1e-6).all() and torch.allclose(w.sum(1), torch.ones(80), atol=1e-4)
    changed = Batch({k: torch.where(new.present[:, [i]], v, 99.0) for i, (k, v) in enumerate(new.inputs.items())}, new.present, new.label)
    assert torch.allclose(m(changed)[0], z)  # what stands in for a missing type cannot matter


def test_contrastive_loss_prefers_matching_pairs():
    b, dims = make()
    m = ContrastiveFusion(dims).eval()
    before = float(m.extra_loss(b))
    opt = torch.optim.Adam(m.parameters(), 1e-2)
    for _ in range(60):
        opt.zero_grad(), (loss := m.extra_loss(b)).backward(), opt.step()
    assert float(loss) < 0.6 * before
    assert float(m.extra_loss(Batch(b.inputs, torch.tensor([[False, False, False, True]] * 80), b.label))) == 0


def test_dropout_passes_vary_and_leave_the_model_unchanged():
    b, dims = make()
    m = [train_fusion(b, dims, torch.ones(80), seed=1, epochs=5)]
    before = ensemble_logits(m, b)
    d = dropout_logits(m, b, passes=6)
    assert d.shape == (1, 6, 80) and (d.std(1) > 0).all() and torch.equal(d, dropout_logits(m, b, passes=6)) and torch.equal(before, ensemble_logits(m, b))


def test_entropy_and_mutual_information():
    assert np.allclose(entropy([0.5, 0, 1]), [1, 0, 0], atol=1e-9)
    assert mutual_information([[2.0], [2.0]])[0] == pytest.approx(0, abs=1e-9) and mutual_information([[9.0], [-9.0]])[0] > 0.9


def test_isotonic_is_monotone():
    rng = np.random.default_rng(0)
    z = rng.normal(size=400)
    p = Isotonic().fit(z, rng.random(400) < 1 / (1 + np.exp(-3 * z))).predict(np.linspace(-4, 4, 50))
    assert (np.diff(p) >= 0).all() and 0.01 <= p.min() < 0.2 and 0.8 < p.max() <= 0.99


def test_distance_flags_unusual_patients():
    rng = np.random.default_rng(0)
    v = pd.DataFrame(rng.normal(size=(100, 4)), index=[f"k{i}" for i in range(100)])
    v.loc["far"] = 8.0
    s = TrainingDistance({"a": v}, [f"k{i}" for i in range(80)]).score(["k90", "far", "unknown"])
    assert s["far"] > 3 * s["k90"] and np.isnan(s["unknown"])


def test_threshold_metrics_and_calibration_line():
    y, p = np.array([1, 1, 1, 0, 0]), np.array([.9, .8, .2, .7, .1])
    r = M.at_threshold(y, p)
    assert r["sensitivity"] == pytest.approx(2 / 3) and r["specificity"] == 0.5 and r["ppv"] == pytest.approx(2 / 3) and r["npv"] == 0.5
    assert M.net_benefit(y, p, 0.5) == pytest.approx(0.2) and np.isnan(M.at_threshold([1], [.9])["specificity"])
    rng = np.random.default_rng(0)
    z = rng.normal(size=20000)
    t = rng.random(20000) < 1 / (1 + np.exp(-z))
    good, sharp = (M.calibration_line(t, 1 / (1 + np.exp(-k * z))) for k in (1, 2))
    assert good["slope"] == pytest.approx(1, abs=.06) and good["intercept"] == pytest.approx(0, abs=.05) and sharp["slope"] == pytest.approx(.5, abs=.04)


def test_paired_tests():
    assert mcnemar([1] * 10 + [0] * 10, [0] * 20)["p"] == pytest.approx(2 / 1024) and mcnemar([1, 0], [1, 0])["p"] == 1
    rng = np.random.default_rng(0)
    y = np.arange(300) % 2
    a, b = y + rng.normal(size=300), rng.normal(size=300)
    r = delong(y, a, b)
    assert r["auroc_a"] == pytest.approx(roc_auc_score(y, a)) and r["p"] < 1e-6 and delong(y, a, a)["p"] == 1


def test_ranking_metrics():
    assert M.precision_at_k(["a", "b", "c"], {"b", "c"}, 2) == 0.5 and M.reciprocal_rank(["a", "b"], {"b"}) == 0.5 and M.reciprocal_rank(["a"], {"z"}) == 0


def test_uncertainty_models_find_errors_only_from_their_own_signals():
    sys.path.insert(0, str(ROOT / "experiments" / "05_abstention"))
    import uncertainty as U
    rng, n = np.random.default_rng(0), 600
    d = pd.DataFrame({c: rng.normal(size=n) for c in U.MODELS["M5 all + shift + missing data"]})
    d = d.assign(key=[f"{i:04d}" for i in range(n)], fold=np.arange(n) % 2, set=np.where(np.arange(n) % 4 < 2, "calib", "test"))
    d["error"] = (d.case_similarity + rng.normal(size=n) * .5 < -0.7).astype(float)
    t = U.score(d)
    r = {m: U.measures(t.error, t[f"risk:{m}"])["error AUROC"] for m in ("M1 none", *U.MODELS)}
    assert r["M1 none"] == 0.5 and r["M3 retrieval"] > 0.85 and r["M2 predictive"] < 0.62 and r["M4 predictive + retrieval"] > 0.8


def test_similar_patients_come_from_training_only():
    from types import SimpleNamespace

    from tmai.retrieval.cases import CaseIndex
    from tmai.types import Modality
    keys = [f"k{i}" for i in range(40)]
    x = pd.DataFrame(np.random.default_rng(0).normal(size=(40, 5)), index=keys)
    x.loc["k39"] = x.loc["k38"]  # an identical twin outside the training patients
    ix = CaseIndex(SimpleNamespace(vectors={Modality.IMAGE: x, Modality.CLINICAL: x}), pd.Series(np.arange(40) % 2, index=keys), keys[:30])
    assert set(ix.search("k38").index) <= set(keys[:30]) and "k3" not in ix.search("k3").index
