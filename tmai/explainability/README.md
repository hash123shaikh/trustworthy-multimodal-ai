# Explainability: does the explanation hold?

<img src="../../docs/images/strip-3-4.svg" width="100%" alt="The patient's journey in seven stops. This folder: prediction and evidence.">

*An explanation can look right and mean nothing. How would you catch it?*

Tests explanations instead of trusting them: what drove a prediction, whether claims follow their sources, and whether the claim checker is right.

> **What it caught:** for cancer type, the heat maps of a trained network touched the tumour no more often than those of an untrained one. [Read the report](../../docs/results/histology/cnn.md)

- **In:** predictions, claims and sources
- **Out:** Shapley values, activation maps, tests with changed evidence and planted errors
- **Used by:** stages [03](../../experiments/03_prediction/README.md) and [04](../../experiments/04_evidence/README.md)

## Files

| File | What it does |
|---|---|
| [`attribution.py`](attribution.py) | What drove a prediction: exact Shapley values and class activation maps |
| [`benchmark.py`](benchmark.py) | Claims whose right answer is known, because the errors were added on purpose to sentences of real abstracts |
| [`counterfactual.py`](counterfactual.py) | Change the literature evidence and see whether the explanation changes with it |
| [`provenance.py`](provenance.py) | Follow a claim to its source, and check that the source still says so |

---

← [reasoning](../reasoning/README.md) · Up: [tmai](../README.md) · [evaluation](../evaluation/README.md) →
