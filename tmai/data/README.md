# Data: from raw files to safe model inputs

<img src="../../docs/images/strip-1-2.svg" width="100%" alt="The patient's journey in seven stops. This folder: scan and features.">

*What if the same patient hides in both training and test? Then every score is a lie. This is where that is prevented.*

Reads the CT scans, readings, RNA and clinical table, decides who is included, and splits patients so that nobody is in both training and test.

- **In:** the public cohorts named in [datasets.md](../../docs/study/datasets.md)
- **Out:** cleaned volumes, tables and patient splits
- **Used by:** stages [01](../../experiments/01_images/README.md) and [02](../../experiments/02_features/README.md)

## Files

| File | What it does |
|---|---|
| [`audit.py`](audit.py) | Leakage checks: split overlap, shortcut association, duplicate scans |
| [`cohort.py`](cohort.py) | Labels, exclusions, allowlisted clinical features and rare/common strata |
| [`dataset.py`](dataset.py) | Assemble samples and batch them when modalities are missing |
| [`expression.py`](expression.py) | GSE103584 RNA-seq (Radiogenomics cohort) |
| [`images.py`](images.py) | CT preprocessing: the same steps for every cohort, with no tumour mask |
| [`notes.py`](notes.py) | Free clinical notes: type, sections, dates, negation and timing, with every item tied to its place in the original text |
| [`readings.py`](readings.py) | Structured radiologist readings (AIM XML), turned into findings and short sentences |
| [`splits.py`](splits.py) | Patient-level repeated folds: train / calibration / test |

---

Up: [tmai](../README.md) · [models](../models/README.md) →
