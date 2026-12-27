import nibabel as nib
import numpy as np
import pytest
import torch
from torch.utils.data import DataLoader

from tmai.config import ImageConfig
from tmai.data.cohort import build_cohort
from tmai.data.dataset import ModalityDropout, MultimodalDataset, collate
from tmai.data.images import CTReadError, cache_path, cached_ct, preprocess_ct
from tmai.types import MODALITIES, Modality


def phantom(path, dz=2.0, flip=False):
    """Body 240x200 mm with two 70 mm-wide lungs, 160 mm tall."""
    dx, nz = 2.0, int(200 / dz)
    x, y = np.meshgrid(np.arange(150) * dx - 150, np.arange(150) * dx - 150, indexing="ij")
    z = np.arange(nz) * dz + dz / 2
    v = np.full((150, 150, nz), -1000, np.int16)
    v[(abs(x) < 120) & (abs(y) < 100)] = 40
    lung = (abs(abs(x) - 60) < 35) & (abs(y) < 60)
    for k in np.flatnonzero((z > 20) & (z < 180)):
        v[..., k][lung] = -850
    v[75:80, 75:80, :] = 3000
    aff = np.diag([dx, dx, dz, 1.0])
    if flip:
        v, aff = v[::-1].copy(), aff.copy()
        aff[0] = [-dx, 0, 0, dx * 149]
    nib.save(nib.Nifti1Image(v, aff), path)
    return path


CFG = ImageConfig(spacing_mm=(2.0, 2.0, 2.0))


def test_physical_size_same_for_thin_and_thick_slices(tmp_path):
    a = preprocess_ct(phantom(tmp_path / "a.nii.gz", 1.0), CFG)
    b = preprocess_ct(phantom(tmp_path / "b.nii.gz", 5.0), CFG)
    assert all(abs(p - q) <= 3 for p, q in zip(a.shape, b.shape))
    assert abs(a.shape[1] * 2 - (160 + 20)) <= 6  # lung height + margins


def test_orientation_invariant_range_and_crop(tmp_path):
    info = {}
    a = preprocess_ct(phantom(tmp_path / "a.nii.gz"), CFG, info)
    b = preprocess_ct(phantom(tmp_path / "b.nii.gz", flip=True), CFG)
    assert info["crop"] == "lung" and torch.allclose(a, b, atol=1e-4)
    assert a.min() >= 0 and a.max() == 1.0


def test_unreadable_file_names_the_path(tmp_path):
    p = phantom(tmp_path / "bad.nii.gz")
    p.write_bytes(p.read_bytes()[:2000])
    with pytest.raises(CTReadError, match="bad.nii.gz"):
        preprocess_ct(p, CFG)


def test_cache(tmp_path):
    p = phantom(tmp_path / "a.nii.gz")
    x = cached_ct("k", p, CFG, tmp_path)
    p.unlink()
    assert torch.equal(x, cached_ct("k", p, CFG, tmp_path))
    assert cache_path("k", CFG, tmp_path) != cache_path("k", ImageConfig(margin_mm=5), tmp_path)


@pytest.fixture
def ds(clinical):
    c = build_cohort(clinical, "histology")
    t = c.table.set_index("key")
    src = {Modality.IMAGE: {k: torch.ones(8) for k in t.index}, Modality.CLINICAL: {k: torch.ones(4) for k in t.index},
           Modality.TEXT: {k: torch.ones(6) for k in t.index[t.cohort == "radiogenomics"]}}
    keys = [*t.index[t.cohort == "lung1"][:3], *t.index[t.cohort == "radiogenomics"][:3]]
    return MultimodalDataset(c, keys, src)


def test_ct_only_patient(ds):
    s = ds[0]
    assert set(s.inputs) == {Modality.IMAGE, Modality.CLINICAL}
    b = collate([ds[0], ds[3]])
    assert b.present.tolist() == [[True, False, False, True], [True, True, False, True]]
    assert b.inputs[Modality.TEXT][0].isnan().all() and Modality.GENOMIC not in b.inputs


def test_batch_has_no_identity(ds):
    b = collate([ds[i] for i in range(len(ds))])
    assert set(vars(b)) == {"inputs", "present", "label"}


def test_dropout_keeps_at_least_one(ds):
    b = collate([ds[i] for i in range(len(ds))])
    drop = ModalityDropout(0.95, 0)
    for _ in range(50):
        d = drop(b)
        assert d.present.any(1).all() and not (d.present & ~b.present).any()
        for m, x in d.inputs.items():
            assert (~x.isnan()).any(1).equal(d.present[:, MODALITIES.index(m)])


def test_loader_with_workers(ds):
    out = list(DataLoader(ds, batch_size=4, collate_fn=collate, num_workers=2))
    assert sum(len(b.label) for b in out) == len(ds)
