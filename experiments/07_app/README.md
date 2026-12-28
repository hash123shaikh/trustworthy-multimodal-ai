# 07_app: files for the case explorer

<img src="../../docs/images/strip-7.svg" width="100%" alt="The patient's journey in seven stops. This folder: app.">

*Thousands of numbers are no use until somebody can look at one patient and ask "why?"*

One job: write what the app shows. It reads saved results only: nothing is trained, predicted or tested again.

> **In:** finished predictions, claims and sources.<br>
> **Out:** [the app](https://hash123shaikh.github.io/trustworthy-multimodal-ai/), where anyone may open the 606 patients of the study.

## Inputs
- `runs/<task>/` from stages 03 to 06
- `cache/ct_*/`: the prepared scans from stage 01
- Tumour outlines of Lung1 and Radiogenomics, for display only

## Run
```bash
python experiments/07_app/outlines.py      # tumour outlines for the CT viewer, a few minutes
python experiments/07_app/export_web.py    # about a minute
```

## Outputs
- [`web/data/`](../../web/data/README.md): public, with credits and licences

## Check
`python -m pytest tests/app` passes. It fails if a patient code of the collections reaches `web/`.

---

← [06_external_test](../06_external_test/README.md) · Up: [experiments](../README.md) · [the app](../../web/README.md) →
