# Trustworthy multimodal AI for evidence-grounded reasoning

Predicts lung cancer histology (and, as an exploratory task, EGFR status) from CT, radiologist readings, RNA expression and clinical data.
Shows the evidence for each generated claim, estimates its own risk of error, and abstains when that risk is too high.

**Question:** does checking a prediction against retrieved evidence improve selective prediction, and does it help or harm rare cases?

Research software. Not for clinical use.

**Version 0.1.0.** Research code, run from the command line. There is no hosted demo.

**Answer so far: no measurable improvement.** Joint minus confidence-only AURC (negative = better):

| Data | Patients | Change | 95% CI |
|---|---|---|---|
| Histology, development | 410 | -0.005 | -0.027 to 0.020 |
| Histology, Lung3 external, run once | 78 | -0.020 | -0.087 to 0.041 |
| EGFR, exploratory | 172 | +0.075 (worse) | 0.023 to 0.129 |

All results and their limits: [docs/RESULTS.md](docs/RESULTS.md). Claim support is an automatic check, not yet human-validated.

## Architecture

```mermaid
flowchart TD
    subgraph P["1. Patient data (any type may be missing)"]
        CT["CT scan"]
        TXT["Radiologist readings"]
        RNA["RNA expression"]
        CLIN["Clinical data"]
    end
    subgraph M["2. Prediction"]
        ENC["Encoders<br/>CT-FM, MedCPT, PCA"]
        FUS["Masked attention fusion<br/>5 seeds"]
        CAL["Calibration and<br/>conformal sets"]
    end
    subgraph R["3. Evidence"]
        SIM["Similar patients<br/>training folds only"]
        FACT["Patient facts<br/>with file and field"]
        LIT["PubMed abstracts<br/>BM25 + MedCPT + FAISS"]
    end
    subgraph X["4. Explanation"]
        VLM["Qwen3-VL-4B<br/>claims with citations"]
        VER["Claim checker<br/>exact rules + entailment"]
    end
    SEL{"5. Selector:<br/>risk of error<br/>too high?"}
    ANS["Answer, evidence<br/>and checked claims"]
    ABS["Abstain, with reasons"]

    CT --> ENC
    TXT --> ENC
    RNA --> ENC
    CLIN --> ENC
    ENC --> FUS --> CAL
    ENC -->|CT features| SIM
    TXT --> FACT
    CLIN --> FACT
    CAL -->|prediction| VLM
    CT -->|key slices| VLM
    FACT --> VLM
    LIT --> VLM
    VLM --> VER
    CAL -->|confidence, disagreement| SEL
    SIM -->|agreement| SEL
    LIT -->|support margin| SEL
    VER -->|share of claims supported| SEL
    SEL -->|no| ANS
    SEL -->|yes| ABS
```

Retrieval and the language model never change the prediction. They explain it and help decide whether to abstain.
Design details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Protocol and its dated changes: [docs/PROTOCOL.md](docs/PROTOCOL.md).

## Folder structure

```text
tmai/                 the library
  data/               cohorts, patient-level splits, CT preparation, readings, RNA, audits
  models/             encoders for tables and single-modality baselines
  fusion/             masked attention fusion, late fusion
  uncertainty/        calibration, conformal sets, abstention selectors
  retrieval/          PubMed corpus, search index, similar cases, patient facts
  reasoning/          prompt, language model, claim checker, abstention policy
  explainability/     claim-to-source links, counterfactual evidence
  evaluation/         metrics, bootstrap intervals, reports
  app/                Streamlit interface
experiments/          one script per stage; data/*.yaml holds the settings
tests/                synthetic tests, plus tests that need the real data
docs/                 design, protocol, results, literature
scripts/fetch.py      checksum-verified downloads
```

Not in the repository: `cache/`, `runs/`, `external/` and `labelling/`. They hold features, patient-level results and downloads.

## Setup

Python 3.12. The full pipeline needs a CUDA 11.8 GPU with 16 GB. `scripts/fetch.py` downloads the two PyTorch wheels with a checksum.

```bash
uv pip install --no-deps torch-2.7.1+cu118-*.whl torchvision-0.22.1+cu118-*.whl
uv pip install --no-deps --require-hashes -r requirements.lock
export PYTHONNOUSERSITE=1 PYTHONPATH=. HF_HOME=/path/to/model_cache
```

## Testing

| Command | Checks | Needs |
|---|---|---|
| `python -m pytest` | splits and leakage, metrics, fusion with missing data, claim checker, external-test logic | nothing: synthetic data |
| `python -m tmai.smoke` | GPU, model quantisation, search | GPU |
| `python -m pytest -m realdata` | patient counts, saved runs, interface | datasets and finished runs |

## Data

The cohorts are public on The Cancer Imaging Archive: NSCLC-Radiomics (Lung1), NSCLC-Radiomics-Genomics (Lung3) and NSCLC Radiogenomics.
RNA expression is GEO GSE103584. This repository contains no patient data. Set your local paths in `DataConfig` in `tmai/config.py`.
The code expects the scans already converted to NIfTI with one clinical table; that conversion is not included here.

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
| `streamlit run tmai/app/main.py --server.address 127.0.0.1 --client.toolbarMode minimal` | interface; needs the saved runs from the stages above |

## Licence

The code is under the [MIT licence](LICENSE). The datasets and pretrained models have their own licences and terms.
