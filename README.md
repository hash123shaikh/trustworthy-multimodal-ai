# Trustworthy multimodal AI for evidence-grounded reasoning

Predicts lung cancer histology (and, as an exploratory task, EGFR status) from CT, radiologist readings, RNA expression and clinical data.
Shows the evidence for each generated claim, estimates its own risk of error, and abstains when that risk is too high.

**Question:** does checking a prediction against retrieved evidence improve selective prediction, and does it help or harm rare cases?

Research software. Not for clinical use.

**[Open the live demo](https://hash123shaikh.github.io/trustworthy-multimodal-ai/)** (made-up patients, real study results). Version 0.3.0.

![Overview page: drag a slider to see how many patients are answered correctly, answered wrongly, or not answered](docs/images/overview.png)
![Case page for a made-up patient: decision, synthetic CT drawing and explanation with citations](docs/images/case.png)

**Answer so far: no measurable improvement.** Joint minus confidence-only AURC (negative = better):

| Data | Patients | Change | 95% CI |
|---|---|---|---|
| Histology, development | 410 | -0.005 | -0.027 to 0.020 |
| Histology, Lung3 external, run once | 78 | -0.020 | -0.087 to 0.041 |
| EGFR, exploratory | 172 | +0.075 (worse) | 0.023 to 0.129 |

All results and their limits: [docs/study/RESULTS.md](docs/study/RESULTS.md). Claim support is an automatic check, not yet human-validated.

## Architecture

```mermaid
flowchart LR
    A["<b>1. Patient data</b><br/>CT, clinical, reading, RNA"] --> B["<b>2. Prediction</b><br/>five models vote"]
    B --> C["<b>3. Evidence</b><br/>patient facts, similar cases, PubMed"]
    C --> D["<b>4. Checked explanation</b><br/>unsupported claims removed"]
    D --> E["<b>5. Answer or abstain</b><br/>by estimated risk of error"]
```

Retrieval and the language model never change the prediction. They explain it and help decide whether to abstain.
Detailed diagram and design: [docs/architecture/system.md](docs/architecture/system.md). Protocol and its dated changes: [docs/study/PROTOCOL.md](docs/study/PROTOCOL.md).

## RAG: how sources are found and checked

```mermaid
flowchart LR
    F["Patient finding"] --> S["Search 10,113<br/>PubMed passages<br/>by word and meaning"]
    S --> R["Keep the most<br/>decisive passages"]
    R --> G["Language model writes<br/>claims with citations"]
    G --> V{"Does the source<br/>say this?"}
    V -->|yes| K["Shown with<br/>its source"]
    V -->|no| X["Removed"]
```

Full RAG architecture, safeguards and test results: [docs/architecture/rag.md](docs/architecture/rag.md).

## Folder structure

```text
experiments/            the study, in the order it runs
  configs/              settings for each task
  01_images/            prepare and audit CT scans
  02_features/          turn scans and readings into vectors
  03_prediction/        predict, calibrate, compare with baselines
  04_evidence/          RAG: retrieve, explain, check
  05_abstention/        decide when not to answer
  06_external_test/     locked test on a third hospital
  07_app/               write the files the app shows
tmai/                   the library: data, models, fusion, uncertainty, retrieval,
                        reasoning, explainability, evaluation, app
web/                    the case explorer, with made-up demo patients
docs/                   architecture/, study/, results/
tests/                  data, prediction, evidence, evaluation, pipeline, app
requirements/           pinned packages
```

Each stage folder has a `CONTEXT.md` with its inputs, command, outputs and check. Start at [AGENTS.md](AGENTS.md).

Not in the repository: `cache/`, `runs/`, `external/` and `labelling/`. They hold features, patient-level results and downloads.

## Setup

Python 3.12. The full pipeline needs a CUDA 11.8 GPU with 16 GB. `scripts/fetch.py` downloads the two PyTorch wheels with a checksum.

```bash
uv pip install --no-deps torch-2.7.1+cu118-*.whl torchvision-0.22.1+cu118-*.whl
uv pip install --no-deps --require-hashes -r requirements/requirements.lock
export PYTHONNOUSERSITE=1 PYTHONPATH=. HF_HOME=/path/to/model_cache
```

## The app

| Command | Shows |
|---|---|
| `python -m tmai.app.serve --demo` | the public demo; needs no data, GPU or packages beyond the setup |
| `python experiments/07_app/export_web.py`, then `python -m tmai.app.serve` | your own finished runs, with CT slices |

Open http://127.0.0.1:8600. The server only accepts connections from the same computer, because the real runs are patient-level.

## Testing

| Command | Checks | Needs |
|---|---|---|
| `python -m pytest` | splits and leakage, metrics, demo files and web server, fusion with missing data, claim checker, external-test logic | nothing: synthetic data |
| `python -m tmai.smoke` | GPU, model quantisation, search | GPU |
| `python -m pytest -m realdata` | patient counts, saved runs, interface | datasets and finished runs |

## Data

The cohorts are public on The Cancer Imaging Archive: NSCLC-Radiomics (Lung1), NSCLC-Radiomics-Genomics (Lung3) and NSCLC Radiogenomics.
RNA expression is GEO GSE103584. This repository contains no patient data. Set your local paths in `DataConfig` in `tmai/config.py`.
The code expects the scans already converted to NIfTI with one clinical table; that conversion is not included here.

## Run the study

Follow the seven stages in [experiments/CONTEXT.md](experiments/CONTEXT.md). Stage 06 is a locked test that has already been run once.
`streamlit run tmai/app/main.py --server.address 127.0.0.1` opens a simple audit view of saved runs.

## Licence

The code is under the [MIT licence](LICENSE). The datasets and pretrained models have their own licences and terms.
