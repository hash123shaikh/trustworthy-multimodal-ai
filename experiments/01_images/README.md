# 01_images: prepare the CT scans

<img src="../../docs/images/strip-1.svg" width="100%" alt="The patient's journey in seven stops. This folder: scan.">

*Two scanners, two settings, two very different pictures of the same kind of tumour. How do you make them comparable?*

One job: give every scan the same spacing, intensity and crop.

> **In:** a CT scan as the hospital made it.<br>
> **Out:** the lungs only, every voxel 3 x 1 x 1 mm, every intensity on the same scale. No outline of the tumour is used.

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

---

Up: [experiments](../README.md) · [02_features](../02_features/README.md) →
