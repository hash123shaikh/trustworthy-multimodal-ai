# 02_features: turn data into vectors

<img src="../../docs/images/strip-2.svg" width="100%" alt="The patient's journey in seven stops. This folder: features.">

*A scan has millions of voxels. Which few hundred numbers are worth keeping?*

One job: encode CT with CT-FM and readings with MedCPT. Both encoders stay frozen.

> **In:** a lung volume, or a sentence such as "Axial location: peripheral".<br>
> **Out:** 512 numbers from CT-FM for the scan, 768 from MedCPT for the text.

## Inputs
- `cache/ct_*/` from stage 01
- Radiologist readings (`aim_zip` in `tmai/config.py`)

## Run
```bash
python experiments/02_features/encode.py --config C
python experiments/02_features/encode_others.py   # exploratory: nine other encoders, development patients only
```

## Outputs
- `cache/image_*.parquet`
- `cache/text.parquet`
- `cache/image_<encoder>_*.parquet`, `cache/text_<encoder>.parquet`: other encoders

## Check
`python -m pytest -m realdata tests/data` passes.

---

← [01_images](../01_images/README.md) · Up: [experiments](../README.md) · [03_prediction](../03_prediction/README.md) →
