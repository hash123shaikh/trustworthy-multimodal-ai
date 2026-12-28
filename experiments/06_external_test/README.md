# 06_external_test: the locked test

One job: test once on a hospital that was never used for development (Lung3).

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

Up: [experiments](../README.md) | Previous: [05_abstention](../05_abstention/README.md) | Next: [07_app](../07_app/README.md)
