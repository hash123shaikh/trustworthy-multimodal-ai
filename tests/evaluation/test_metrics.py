import numpy as np
import pytest

from tmai.evaluation import metrics as M
from tmai.evaluation.stats import bootstrap_ci


def test_ece_hand_worked():
    y, p = [0, 1, 1, 1], [0.1, 0.1, 0.9, 0.9]
    assert M.ece(y, p) == pytest.approx(0.5 * 0.4 + 0.5 * 0.1)
    assert M.ece([1, 0], [1.0, 0.0]) == 0


def test_single_class_is_nan():
    assert np.isnan(M.auroc([1, 1], [.2, .3])) and np.isnan(M.auprc([0, 0], [.2, .3]))
    r = bootstrap_ci(lambda i: M.auroc(np.ones(5)[i], np.arange(5)[i]), 5, 50)
    assert np.isnan(r["low"])


def test_aurc_hand_worked():
    e = np.array([0, 0, 1, 1])
    assert M.aurc(e, [1, 2, 3, 4]) == pytest.approx((0 + 0 + 1 / 3 + 1 / 2) / 4)
    assert M.aurc(e, [4, 3, 2, 1]) == pytest.approx((1 + 1 + 2 / 3 + 1 / 2) / 4)
    assert M.aurc(e, [7, 7, 7, 7]) == pytest.approx(0.5)  # a constant score has no skill
    assert M.risk_at_coverage(e, [1, 2, 3, 4], 0.5) == 0


def test_random_score_has_aurc_near_error_rate():
    rng = np.random.default_rng(0)
    e = rng.random(20000) < 0.3
    assert M.aurc(e, rng.random(20000)) == pytest.approx(0.3, abs=0.02)


def test_ca_aurc_reveals_minority_failure():
    y = np.array([0] * 90 + [1] * 10)
    e = (y == 1).astype(int)
    s = y + np.linspace(0, .1, 100)
    assert M.aurc(e, s) < 0.02 and M.ca_aurc(e, s, y) == pytest.approx(0.5)


def test_stratum_gap():
    e, s = np.array([0, 0, 1, 1, 0]), np.array([1, 2, 3, 4, 5])
    g = M.stratum_gap(e, s, np.array([0, 0, 1, 1, 0]), 0.8)
    assert g["risk_rare"] == 1 and g["risk_common"] == 0 and g["coverage_common"] == pytest.approx(2 / 3)
    tie = M.stratum_gap([1, 0, 1, 0], [1, 1, 1, 1], [1, 1, 0, 0], 0.5)
    assert tie["risk_rare"] == pytest.approx(.5) and tie["coverage_rare"] == pytest.approx(.5)


def test_retrieval():
    assert M.recall_at_k(["a", "b", "c"], {"a", "z"}, 2) == 0.5
    assert M.ndcg_at_k(["a", "b"], {"a": 1.0, "b": 0.0}, 2) == 1.0
    assert M.ndcg_at_k(["b", "a"], {"a": 1.0}, 2) == pytest.approx(1 / np.log2(3))


def test_bootstrap_covers_mean():
    x = np.random.default_rng(1).normal(5, 1, 400)
    r = bootstrap_ci(lambda i: x[i].mean(), 400, 500)
    assert r["low"] < 5 < r["high"] and r["high"] - r["low"] == pytest.approx(2 * 1.96 / 20, rel=.2)
