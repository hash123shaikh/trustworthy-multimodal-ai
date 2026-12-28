# 01_images: prepare the CT scans

One job: give every scan the same spacing, intensity and crop.

## Inputs
- Scans and the clinical table in `ready_dir` (set in `tmai/config.py`)

## Run
```bash
python experiments/01_images/prepare_images.py --config C
python experiments/01_images/audit_images.py --config C   # after stage 02
```

## Outputs
- `cache/ct_*/`: one volume per patient
- `docs/results/<task>/audit_images.md`: crop sizes, repeated scans, hospital fingerprint

## Check
Read the audit: no repeated patient, and no crop of an implausible size.

Up: [experiments](../README.md) | Next: [02_features](../02_features/README.md)
