# Trustworthy multimodal AI for evidence-grounded reasoning

Predicts lung cancer histology (and, as an exploratory task, EGFR status) from CT, radiologist readings, RNA expression and clinical data.
Shows the evidence for each generated claim, estimates its own risk of error, and abstains when that risk is too high.

**Question:** does checking a prediction against retrieved evidence improve selective prediction, and does it help or harm rare cases?

Research software. Not for clinical use.

- Design: `docs/ARCHITECTURE.md`. Protocol, fixed before any result: `docs/PROTOCOL.md`. Literature: `docs/literature.md`.
- Results: `docs/results_*.md`, written by the scripts below. Progress: `docs/STATUS.md`.

## Setup

Python 3.12, CUDA 11.8 GPU with 16 GB. `scripts/fetch.py` downloads the two PyTorch wheels with a checksum.

```bash
uv pip install --no-deps torch-2.7.1+cu118-*.whl torchvision-0.22.1+cu118-*.whl
uv pip install --no-deps --require-hashes -r requirements.lock
export PYTHONNOUSERSITE=1 HF_HOME=/mnt/data2/code/hf_cache PYTHONPATH=.
python -m pytest                 # synthetic data only
python -m pytest -m realdata     # needs the local datasets
python -m tmai.smoke             # GPU check
```

## Stages

Each reads the output of the one before. Replace `C` with `experiments/data/histology.yaml` or `experiments/data/egfr.yaml`.

| Command | Result |
|---|---|
| `python experiments/prepare_images.py --config C` | cached CT volumes |
| `python experiments/encode.py --config C` | CT-FM and MedCPT features |
| `python experiments/audit_images.py --config C` | crop sizes, repeated scans, hospital fingerprint |
| `python experiments/baselines.py --config C` | single modalities, hospital-only and presence-only controls |
| `python experiments/fusion.py --config C` | fusion, calibration, ablations, label-permutation check |
| `python experiments/evidence.py --config C` | retrieval, explanations, claim checks |
| `python experiments/selective.py --config C` | main result: joint against confidence-only selection |
| `python experiments/counterfactual.py --config C` | do explanations follow their evidence? |
| `python experiments/labelling.py --config C` | blinded sheets for human raters |
| `python experiments/external.py --config C --i-understand-this-runs-once` | locked external test |
| `streamlit run tmai/app/main.py --server.address 127.0.0.1 --client.toolbarMode minimal` | interface, saved runs only |
