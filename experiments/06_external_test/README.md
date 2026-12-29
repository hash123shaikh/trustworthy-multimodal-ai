# 06_external_test: the locked test

<img src="../../docs/images/strip-6.svg" width="100%" alt="The patient's journey in seven stops. This folder: new dataset.">

*One new dataset. One attempt. No second try.*

One job: test once on a dataset that was never used for development (Lung3). It comes from the same centre as Lung1 (MAASTRO), so it tests new patients, not a new hospital.

> **What happened:** in 78 new patients, checking the evidence made no clear difference: -0.020 (-0.087 to 0.041). [Read the report](../../docs/results/histology/external.md)

## Inputs
- Finished stages 03 to 05 for histology
- `docs/study/PROTOCOL.md`

## Run
```bash
# Already run. Do not run it again: a second run would no longer be an untouched test.
python experiments/06_external_test/external.py --config experiments/configs/histology.yaml --i-understand-this-runs-once
```

## Outputs
- `runs/histology/external/`, including a log of every attempt
- `docs/results/histology/external.md`

## Check
The attempt log shows one completed run.

---

← [05_abstention](../05_abstention/README.md) · Up: [experiments](../README.md) · [07_app](../07_app/README.md) →
