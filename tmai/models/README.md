# Models: encoders and baselines

<img src="../../docs/images/strip-2-3.svg" width="100%" alt="The patient's journey in seven stops. This folder: features and prediction.">

*Before trusting a clever model, ask what a simple one can do.*

Turns features into fold-safe inputs, and holds the simple baselines and comparison networks. The main CT encoder (CT-FM) is loaded in stage 02 and MedCPT in [`retrieval`](../retrieval/README.md).

- **In:** CT volumes, texts and tables from [`data`](../data/README.md)
- **Out:** reduced features and baseline predictions
- **Used by:** stages [02](../../experiments/02_features/README.md) and [03](../../experiments/03_prediction/README.md)

## Files

| File | What it does |
|---|---|
| [`baselines.py`](baselines.py) | Logistic baselines: clinical only, single modality, hospital only, modality presence only |
| [`cnn.py`](cnn.py) | CNNs trained on the study's own training patients |
| [`encoders.py`](encoders.py) | Other frozen encoders, compared with CT-FM and MedCPT. ImageNet and Kinetics models never saw these scans |
| [`tabular.py`](tabular.py) | Fold-fitted features: everything here sees training patients only |

---

← [data](../data/README.md) · Up: [tmai](../README.md) · [fusion](../fusion/README.md) →
