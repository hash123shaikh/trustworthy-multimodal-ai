# Experiments: the study in seven stages

| Stage | Job | Main output |
|---|---|---|
| [01_images](01_images/CONTEXT.md) | prepare and audit CT scans | `cache/ct_*` |
| [02_features](02_features/CONTEXT.md) | turn scans and readings into vectors | `cache/image_*.parquet`, `cache/text.parquet` |
| [03_prediction](03_prediction/CONTEXT.md) | predict, calibrate, compare with baselines | `runs/<task>/fusion/` |
| [04_evidence](04_evidence/CONTEXT.md) | RAG: retrieve, explain, check | `runs/<task>/evidence/` |
| [05_abstention](05_abstention/CONTEXT.md) | decide when not to answer | `runs/<task>/selective/` |
| [06_external_test](06_external_test/CONTEXT.md) | locked test on a third hospital | `runs/histology/external/` |
| [07_app](07_app/CONTEXT.md) | write the files the app shows | `runs/web/`, `web/demo/` |

Run from the repository root. `C` is `experiments/configs/histology.yaml` or `experiments/configs/egfr.yaml`.
Each stage reads what the earlier ones wrote and stops with an error if it is missing.

Outputs are not kept beside each stage, because they are patient-level: they go to `cache/` and `runs/`, which git ignores.
Reports with group totals only go to `docs/results/<task>/`.
