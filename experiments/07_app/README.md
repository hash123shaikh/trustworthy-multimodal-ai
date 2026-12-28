# 07_app: files for the case explorer

<img src="../../docs/images/strip-7.svg" width="100%" alt="The patient's journey in seven stops. This folder: app.">

*Thousands of numbers are no use until somebody can look at one patient and ask "why?"*

One job: write what the app shows. Real patients and made-up patients go to separate folders.

> **In:** finished predictions, claims and sources.<br>
> **Out:** [the app](https://hash123shaikh.github.io/trustworthy-multimodal-ai/), with six made-up patients that anyone may open.

## Inputs
- `runs/<task>/` from stages 03 to 06
- `experiments/07_app/demo_cases.py`: the made-up patients

## Run
```bash
python experiments/07_app/export_web.py          # real patients, private
python experiments/07_app/export_web.py --demo   # made-up patients, public
```

## Outputs
- `runs/web/`: private, ignored by git
- `web/demo/`: public

## Check
`python -m pytest tests/app` passes. It fails if a real case code or a scan reaches `web/`.

---

← [06_external_test](../06_external_test/README.md) · Up: [experiments](../README.md) · [the app](../../web/README.md) →
