# Uncertainty: how sure is the system, and why

<img src="../../docs/images/strip-3-5.svg" width="100%" alt="The patient's journey in seven stops. This folder: prediction, and answer or not.">

*A model says 79%. Does that mean it is right 79 times out of 100?*

Calibrates probabilities, builds conformal sets and estimates the risk that a prediction is wrong.

> **[Case 087](https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/case/histology-087):** both diagnoses stay plausible, so the system does not choose between them.

- **In:** predictions of the five models, evidence signals
- **Out:** calibrated probability, set of plausible diagnoses, risk of error
- **Used by:** stages [03](../../experiments/03_prediction/README.md) and [05](../../experiments/05_abstention/README.md)

## Files

| File | What it does |
|---|---|
| [`calibration.py`](calibration.py) | Temperature scaling, ensemble disagreement and class-conditional conformal sets |
| [`selectors.py`](selectors.py) | Selectors: estimate the chance that a prediction is wrong, from chosen signals |
| [`shift.py`](shift.py) | How far is a patient from the training patients? |

---

← [fusion](../fusion/README.md) · Up: [tmai](../README.md) · [retrieval](../retrieval/README.md) →
