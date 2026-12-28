# 03_prediction: predict and calibrate

One job: estimate the diagnosis and its probability, and compare with simple baselines.

## Inputs
- `cache/image_*.parquet` and `cache/text.parquet` from stage 02
- Clinical table and RNA

## Run
```bash
python experiments/03_prediction/baselines.py --config C
python experiments/03_prediction/fusion.py --config C
python experiments/03_prediction/ablation_tumour.py --config C   # optional
python experiments/03_prediction/compare_fusion.py --config C    # exploratory: other fusion and calibration methods
python experiments/03_prediction/compare_encoders.py --config C  # exploratory: needs encode_others.py
python experiments/03_prediction/cnn.py --config C               # exploratory: trained CNNs and Grad-CAM
python experiments/03_prediction/attribution.py --config C       # exploratory: Shapley values, CT-FM maps
```

## Outputs
- `runs/<task>/baselines/`, `runs/<task>/fusion/`
- `docs/results/<task>/baselines.md`, `fusion.md`, `tumour_ablation.md`,
  `fusion_methods.md`, `encoders.md`, `cnn.md`, `attribution.md`

## Check
In `fusion.md`, the run with shuffled labels scores about 0.5 within each hospital. If not, labels are leaking.

Up: [experiments](../README.md) | Previous: [02_features](../02_features/README.md) | Next: [04_evidence](../04_evidence/README.md)
