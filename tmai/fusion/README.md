# Fusion: combine whatever data a patient has

The prediction model of the study is `AttentionFusion`. Missing data types get exactly zero weight.

- **In:** one feature vector for each available data type
- **Out:** one prediction per patient and per ensemble member
- **Used by:** stage [03](../../experiments/03_prediction/README.md)

## Files

| File | What it does |
|---|---|
| [`attention.py`](attention.py) | Masked attention over modality tokens |
| [`late.py`](late.py) | Late fusion baseline: mean logit of the available single-modality logistic models |
| [`variants.py`](variants.py) | Other ways to combine data types, compared with the registered attention fusion. All accept missing types |

## Main settings

Width 32, 4 attention heads, dropout 0.3, data types hidden at random with probability 0.3, 5 seeds. All settings: [main README](../../README.md#fusion-model).

Up: [tmai](../README.md) | Previous: [models](../models/README.md) | Next: [uncertainty](../uncertainty/README.md)
