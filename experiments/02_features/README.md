# 02_features: turn data into vectors

One job: encode CT with CT-FM and readings with MedCPT. Both encoders stay frozen.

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

Up: [experiments](../README.md) | Previous: [01_images](../01_images/README.md) | Next: [03_prediction](../03_prediction/README.md)
