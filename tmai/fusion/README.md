# Fusion: combine whatever data a patient has

<img src="../../docs/images/strip-3.svg" width="100%" alt="The patient's journey in seven stops. This folder: prediction.">

*One patient has a scan, a reading and RNA. The next has only a scan and a clinical table. How can one model serve both?*

The prediction model of the study is `AttentionFusion`. Missing data types get exactly zero weight.

> **[Case 087](https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/case/histology-087):** CT and clinical data are there, the reading and RNA are not. The model looks only at what is there and leans towards adenocarcinoma, 58% sure.

- **In:** one feature vector for each available data type
- **Out:** one prediction per patient and per ensemble member
- **Used by:** stage [03](../../experiments/03_prediction/README.md)

## Files

| File | What it does |
|---|---|
| [`attention.py`](attention.py) | the study's model: attention that skips missing data types |
| [`late.py`](late.py) | the simple rival: one logistic model per data type, then their average |
| [`variants.py`](variants.py) | the challengers: early, gated, cross-attention and contrastive fusion |

## Main settings

Width 32, 4 attention heads, dropout 0.3, data types hidden at random with probability 0.3, 5 seeds. All settings: [main README](../../README.md#fusion-model).

---

← [models](../models/README.md) · Up: [tmai](../README.md) · [uncertainty](../uncertainty/README.md) →
