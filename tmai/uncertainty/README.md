# Uncertainty: how sure is the system, and why

Calibrates probabilities, builds conformal sets and estimates the risk that a prediction is wrong.

- **In:** predictions of the five models, evidence signals
- **Out:** calibrated probability, set of plausible diagnoses, risk of error
- **Used by:** stages [03](../../experiments/03_prediction/README.md) and [05](../../experiments/05_abstention/README.md)

## Files

| File | What it does |
|---|---|
| [`calibration.py`](calibration.py) | Temperature scaling, ensemble disagreement and class-conditional conformal sets |
| [`selectors.py`](selectors.py) | Selectors: estimate the chance that a prediction is wrong, from chosen signals |
| [`shift.py`](shift.py) | How far is a patient from the training patients? |

Up: [tmai](../README.md) | Previous: [fusion](../fusion/README.md) | Next: [retrieval](../retrieval/README.md)
