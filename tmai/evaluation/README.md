# Evaluation: metrics and intervals

<img src="../../docs/images/strip-3-6.svg" width="100%" alt="The patient's journey in seven stops. This folder: prediction to new hospital.">

*A single score can hide a hospital where the model fails. These numbers are not allowed to hide anything.*

All scores of the study, always per hospital and for rare and common patients.

- **In:** predictions and true diagnoses
- **Out:** tables with 95% intervals in [docs/results](../../docs/results/README.md)
- **Used by:** every stage from [03](../../experiments/03_prediction/README.md) on

## Files

| File | What it does |
|---|---|
| [`metrics.py`](metrics.py) | Metrics. A quantity that cannot be estimated is NaN, never a misleading number |
| [`report.py`](report.py) | Discrimination and calibration by cohort, stratum and modality pattern |
| [`stats.py`](stats.py) | Patient-level bootstrap. Fitted models are held fixed |

---

← [explainability](../explainability/README.md) · Up: [tmai](../README.md) · [app](../app/README.md) →
