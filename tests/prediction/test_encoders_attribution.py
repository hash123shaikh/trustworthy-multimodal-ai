"""Encoders, trained CNNs, activation maps and Shapley values, on synthetic data."""
import numpy as np
import pytest
import torch
from sklearn.metrics import roc_auc_score

from tmai.explainability.attribution import class_map, map_agreement, shapley
from tmai.models.cnn import SliceResNet, SmallCNN3D, predict_cnn, train_cnn
from tmai.models.encoders import lung_slices, normalise, slice_rows, square


def test_shapley_adds_up_and_shares_an_interaction():
    phi = shapley("abc", lambda s: np.array([2.0 * ("a" in s) + 3.0 * ("a" in s and "b" in s)]))
    assert phi["a"][0] == pytest.approx(3.5) and phi["b"][0] == pytest.approx(1.5) and phi["c"][0] == 0


def test_activation_map_equals_the_gradient_map():
    g = torch.Generator().manual_seed(0)
    maps = torch.randn(8, 3, 4, 4, generator=g, requires_grad=True)
    w = torch.randn(8, generator=g)
    g = torch.autograd.grad((maps.mean((1, 2, 3)) * w).sum(), maps)[0].mean((1, 2, 3))  # Grad-CAM weights
    want = torch.tensordot(g, maps, 1).clamp(min=0)
    got = class_map(maps, w, 1)
    assert torch.allclose(got / got.sum(), want / want.sum(), atol=1e-5)
    assert ((class_map(maps, w, 0) > 0) & (got > 0)).sum() == 0


def test_map_agreement():
    t = torch.zeros(4, 4)
    t[0, 0] = 1
    on = map_agreement(t * 2, t)
    even = map_agreement(torch.ones(4, 4), t)
    assert on["on_tumour"] == 1 and on["peak_hit"] == 1 and even["on_tumour"] == pytest.approx(even["by_chance"]) == pytest.approx(1 / 16)
    assert np.isnan(map_agreement(torch.zeros(4, 4), t)["on_tumour"])


def test_slices_keep_shape_and_order():
    x = torch.zeros(1, 40, 60, 100)
    x[0, 30:] = 1
    s = lung_slices(x, 64)
    assert s.shape == (16, 64, 64) and s[-1].max() > .99 and s[0].max() == 0 and (s[-1, :5] == 0).all()  # padded above and below
    assert (slice_rows(40).diff() >= 0).all() and slice_rows(40)[0] == 4 and normalise(s).shape == (16, 3, 64, 64)
    assert square(torch.ones(2, 10, 10), 20).min() > .99


def test_small_cnn_learns_a_bright_spot_and_is_reproducible():
    g = torch.Generator().manual_seed(0)
    y = (torch.arange(48) % 2).float()
    x = torch.rand(48, 16, 32, 32, generator=g) * .3
    x[y == 1, 6:10, 12:20, 12:20] += .6
    c = torch.zeros(48, 3)

    def fit():
        torch.manual_seed(0)
        return train_cnn(SmallCNN3D(3, width=8), x[:32], y[:32], torch.ones(32), c[:32], 0, epochs=12)
    a, b = (predict_cnn(fit(), x[32:], c[32:]) for _ in range(2))
    assert roc_auc_score(y[32:], a) > .9 and torch.allclose(a, b)


def test_slice_network_maps_match_its_output():
    m = SliceResNet(pretrained=False).eval()
    x = torch.rand(2, 3, 64, 64)
    maps = m.maps(x)
    assert maps.shape == (2, 3, 512, 2, 2) and torch.allclose(m.head(maps.mean((1, 3, 4))).squeeze(-1), m(x), atol=1e-5)
