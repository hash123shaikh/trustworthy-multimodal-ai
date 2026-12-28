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
```

## Outputs
- `runs/<task>/baselines/`, `runs/<task>/fusion/`
- `docs/results/<task>/baselines.md`, `fusion.md`, `tumour_ablation.md`

## Check
In `fusion.md`, the run with shuffled labels scores about 0.5 within each hospital. If not, labels are leaking.
