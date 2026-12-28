"""CNNs trained on the study's own training patients."""
from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn

from tmai.models.encoders import normalise


class SmallCNN3D(nn.Module):
    """Four convolution blocks over the whole lung volume; clinical variables are optional."""
    EPOCHS, BATCH, LR = 40, 16, 1e-3

    def __init__(self, clinical: int = 0, width: int = 16):
        super().__init__()
        c = [1, width, 2 * width, 4 * width, 8 * width]
        self.body = nn.Sequential(*(nn.Sequential(nn.Conv3d(a, b, 3, padding=1, bias=False), nn.GroupNorm(8, b), nn.ReLU(), nn.MaxPool3d(2)) for a, b in zip(c, c[1:])))
        self.clinical = nn.Sequential(nn.Linear(clinical, 16), nn.ReLU()) if clinical else None
        self.head = nn.Sequential(nn.Dropout(0.5), nn.Linear(c[-1] + (16 if clinical else 0), 1))

    def forward(self, x, clinical=None):
        z = self.body(x.unsqueeze(1).float()).amax((2, 3, 4))
        if self.clinical is not None:
            z = torch.cat([z, self.clinical(clinical)], 1)
        return self.head(z).squeeze(-1)


class SliceResNet(nn.Module):
    """ImageNet ResNet-18 applied to 16 slices; the mean over slices is classified."""
    EPOCHS, BATCH, LR = 8, 4, 1e-4

    def __init__(self, pretrained: bool = True):
        super().__init__()
        from torchvision.models import resnet18
        m = resnet18(weights="DEFAULT" if pretrained else None)
        self.body, self.head = nn.Sequential(*list(m.children())[:-2]), nn.Linear(512, 1)

    def maps(self, x):
        """(N, slices, H, W) in [0, 1] -> (N, slices, 512, h, w)."""
        n, k = x.shape[:2]
        return self.body(normalise(x.flatten(0, 1).float())).unflatten(0, (n, k))

    def forward(self, x, clinical=None):
        return self.head(F.dropout(self.maps(x).mean((1, 3, 4)), 0.5, self.training)).squeeze(-1)


def augment(x: torch.Tensor, gen: torch.Generator) -> torch.Tensor:
    """Small shifts and brightness changes. No mirroring: left and right lung differ."""
    dy, dx = (int(v) for v in torch.randint(-6, 7, (2,), generator=gen))
    g = 1 + 0.1 * (torch.rand((len(x), *[1] * (x.dim() - 1)), generator=gen).to(x.device) * 2 - 1)
    return (torch.roll(x, (dy, dx), (-2, -1)).float() * g).clamp(0, 1)


def train_cnn(model: nn.Module, x: torch.Tensor, y: torch.Tensor, w: torch.Tensor, clinical: torch.Tensor | None, seed: int, epochs: int | None = None) -> nn.Module:
    """Fixed number of epochs: no early stopping, so no patient is used to choose when to stop."""
    device, epochs = x.device, epochs or model.EPOCHS
    gen = torch.Generator().manual_seed(seed)
    opt = torch.optim.AdamW(model.parameters(), lr=model.LR, weight_decay=0.05)
    steps = epochs * -(-len(x) // model.BATCH)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, model.LR, total_steps=steps)
    amp = device.type == "cuda"
    scaler = torch.amp.GradScaler(enabled=amp)
    model.train()
    for _ in range(epochs):
        for i in torch.randperm(len(x), generator=gen).split(model.BATCH):
            i = i.to(device)
            with torch.autocast(device.type, torch.float16, enabled=amp):
                z = model(augment(x[i], gen), None if clinical is None else clinical[i])
            loss = (F.binary_cross_entropy_with_logits(z.float(), y[i], reduction="none") * w[i]).mean()
            opt.zero_grad()
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt)
            scaler.update()
            sched.step()
    return model.eval()


@torch.no_grad()
def predict_cnn(model: nn.Module, x: torch.Tensor, clinical: torch.Tensor | None = None, batch: int = 8) -> torch.Tensor:
    out = []
    for i in torch.arange(len(x)).split(batch):
        with torch.autocast(x.device.type, torch.float16, enabled=x.device.type == "cuda"):
            out.append(model(x[i], None if clinical is None else clinical[i]).float().cpu())
    return torch.cat(out)
