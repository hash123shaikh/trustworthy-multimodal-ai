"""Other frozen encoders, compared with CT-FM and MedCPT. ImageNet and Kinetics models never saw these scans."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import torch
import torch.nn.functional as F

IMAGE = {"resnet50": "ResNet-50", "densenet121": "DenseNet-121", "efficientnet_b0": "EfficientNet-B0", "vit_b_16": "ViT-B/16",
         "swin_t": "Swin-T", "r3d_18": "3D ResNet-18"}
TEXT = {"bioclinicalbert": "emilyalsentzer/Bio_ClinicalBERT", "pubmedbert": "microsoft/BiomedNLP-BiomedBERT-base-uncased-abstract",
        "bert": "google-bert/bert-base-uncased"}
_MEAN, _STD = torch.tensor([0.485, 0.456, 0.406]), torch.tensor([0.229, 0.224, 0.225])
_VIDEO_MEAN, _VIDEO_STD = torch.tensor([0.43216, 0.394666, 0.37645]), torch.tensor([0.22803, 0.22145, 0.216989])


def slice_rows(depth: int, n: int = 16) -> torch.Tensor:
    """Evenly spaced slices between 10% and 90% of the height."""
    return torch.linspace(0.1 * (depth - 1), 0.9 * (depth - 1), n).round().long()


def square(x: torch.Tensor, size: int) -> torch.Tensor:
    """(N, H, W) -> (N, size, size), padded with zeros so that shapes are kept."""
    h, w = x.shape[1:]
    m = max(h, w)
    x = F.pad(x, ((m - w) // 2, m - w - (m - w) // 2, (m - h) // 2, m - h - (m - h) // 2))
    return F.interpolate(x[None], size=(size, size), mode="bilinear", antialias=True, align_corners=False)[0]


def lung_slices(x: torch.Tensor, size: int = 224, n: int = 16) -> torch.Tensor:
    """Prepared CT (1, S, P, L) -> (n, size, size) in the lung window, scaled to [0, 1]."""
    hu = x[0, slice_rows(x.shape[1], n)].float() * 3072 - 1024
    return square(((hu + 1000) / 1400).clamp(0, 1), size)


def normalise(s: torch.Tensor, video: bool = False) -> torch.Tensor:
    m, d = (_VIDEO_MEAN, _VIDEO_STD) if video else (_MEAN, _STD)
    return (s[:, None] - m.to(s)[:, None, None]) / d.to(s)[:, None, None]


class ImageEncoder:
    """The network without its last layer. Slice models return the mean over slices."""

    def __init__(self, name: str, device: str = "cuda"):
        import torchvision.models as T
        self.video, self.device = name == "r3d_18", device
        model = T.video.r3d_18(weights="KINETICS400_V1") if self.video else T.get_model(name, weights="IMAGENET1K_V2" if name == "resnet50" else "DEFAULT")
        for last in ("fc", "classifier", "heads", "head"):
            if hasattr(model, last):
                setattr(model, last, torch.nn.Identity())
                break
        self.model = model.to(device).eval()

    @torch.no_grad()
    def __call__(self, x: torch.Tensor) -> np.ndarray:
        s = normalise(lung_slices(x, 112 if self.video else 224).to(self.device), self.video)
        with torch.autocast(self.device, torch.float16, enabled=self.device == "cuda"):
            z = self.model(s.transpose(0, 1)[None]) if self.video else self.model(s)
        return z.float().mean(0).cpu().numpy()


class TextEncoder:
    """Mean of the word vectors of the last layer: these models have no trained sentence vector."""

    def __init__(self, name: str, device: str = "cuda"):
        from transformers import AutoModel, AutoTokenizer
        repo = TEXT.get(name, name)
        self.tok, self.model = AutoTokenizer.from_pretrained(repo), AutoModel.from_pretrained(repo).to(device).eval()

    @torch.no_grad()
    def __call__(self, texts: Sequence[str], batch: int = 32) -> np.ndarray:
        out = []
        for i in range(0, len(texts), batch):
            t = self.tok(list(texts[i:i + batch]), truncation=True, padding=True, max_length=512, return_tensors="pt").to(self.model.device)
            z, m = self.model(**t).last_hidden_state.float(), t.attention_mask.unsqueeze(-1)
            out.append(((z * m).sum(1) / m.sum(1)).cpu().numpy())
        return np.concatenate(out)
