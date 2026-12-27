"""Local language models: the explainer (vision-language) and the entailment checker."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import torch

VLM = "Qwen/Qwen3-VL-4B-Instruct"
NLI = "MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli"


def ct_montage(x: torch.Tensor, height: int = 224):
    """Three axial slices (lung window) at 1/4, 1/2 and 3/4 of the lung height. `x`: (1, S, P, L) scaled as in ImageConfig."""
    from PIL import Image
    hu = x[0].float() * 3072 - 1024
    tiles = []
    for f in (0.75, 0.5, 0.25):
        s = hu[int(f * (hu.shape[0] - 1))]  # rows run to posterior, columns to patient left: the usual radiology view
        a = ((s + 1000) / 1400).clamp(0, 1).mul(255).byte().numpy()
        im = Image.fromarray(a)
        tiles.append(im.resize((max(1, round(im.width * height / im.height)), height)))
    out = Image.new("L", (sum(t.width for t in tiles), height))
    left = 0
    for t in tiles:
        out.paste(t, (left, 0))
        left += t.width
    return out.convert("RGB")


class VisionLanguage:
    """Greedy decoding, so a rerun gives the same text. fp16: this GPU has no native bf16."""

    def __init__(self, name: str = VLM, device: str = "cuda"):
        from transformers import AutoModelForImageTextToText, AutoProcessor
        self.proc = AutoProcessor.from_pretrained(name)
        self.model = AutoModelForImageTextToText.from_pretrained(name, dtype=torch.float16, attn_implementation="sdpa").to(device).eval()

    @torch.no_grad()
    def __call__(self, system: str, users: Sequence[str], images: Sequence | None = None, max_new_tokens: int = 420) -> list[str]:
        msgs = []
        for i, u in enumerate(users):
            content = ([{"type": "image", "image": images[i]}] if images is not None else []) + [{"type": "text", "text": u}]
            msgs.append([{"role": "system", "content": [{"type": "text", "text": system}]}, {"role": "user", "content": content}])
        self.proc.tokenizer.padding_side = "left"
        t = self.proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True, return_dict=True,
                                          return_tensors="pt", processor_kwargs={"padding": True}).to(self.model.device)
        t.pop("token_type_ids", None)
        out = self.model.generate(**t, max_new_tokens=max_new_tokens, do_sample=False)
        return self.proc.batch_decode(out[:, t["input_ids"].shape[1]:], skip_special_tokens=True)


class Entailment:
    def __init__(self, name: str = NLI, device: str = "cuda"):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForSequenceClassification.from_pretrained(name).float().to(device).eval()
        lab = {v.lower(): int(k) for k, v in self.model.config.id2label.items()}
        self.order = [lab["entailment"], lab["neutral"], lab["contradiction"]]

    @torch.no_grad()
    def __call__(self, pairs: Sequence[tuple[str, str]], batch: int = 16) -> np.ndarray:
        out = []
        for i in range(0, len(pairs), batch):
            a, b = zip(*pairs[i:i + batch])
            t = self.tok(list(a), list(b), truncation="only_first", max_length=512, padding=True, return_tensors="pt").to(self.model.device)
            out.append(self.model(**t).logits.float().softmax(-1)[:, self.order].cpu().numpy())
        return np.concatenate(out)

    def entail(self, pairs) -> np.ndarray:
        return self(pairs)[:, 0]
