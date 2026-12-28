# Folders, computer and software

## Folder names in the blueprint and here

The blueprint suggests one folder per kind of file. This repository has one folder per study stage, so that the order of the work is visible.

| Blueprint | Here |
|---|---|
| `data/raw/` | outside the repository, read only (`ready_dir` in `tmai/config.py`); PubMed and RNA in `external/` |
| `data/interim/`, `data/processed/` | `cache/` |
| `data/splits/` | made by [`splits.py`](../../tmai/data/splits.py) from a fixed seed, so nothing needs to be stored |
| `data/metadata/` | [`datasets.md`](datasets.md) |
| `configs/` | `experiments/configs/` |
| `src/` | `tmai/` |
| `agents/` | `.claude/agents/` |
| `checkpoints/` | not kept: the models are small and are trained again from the seed in minutes |
| `retrieval_index/` | `cache/passage_vectors.npy`; the FAISS index is built from it in seconds |
| `reports/` | `docs/results/` |
| `app/` | `web/` (app), `tmai/app/` (server) |
| `notebooks/` | [`notebooks/`](../../notebooks/results_tour.ipynb): one tour of the public results |
| `experiments/`, `tests/`, `scripts/`, `docs/` | the same |

`cache/`, `runs/`, `external/` and `labelling/` hold patient-level or downloaded data. They never enter git or the Docker image.

## Computer

| | Blueprint, first version | Used |
|---|---|---|
| GPU | 12 to 16 GB | Quadro RTX 5000, 16 GB |
| Memory | 32 GB | 62 GB |
| Processor | 8 cores | 24 threads |

## Software

| Purpose | Tool |
|---|---|
| Models | PyTorch, torchvision, MONAI, Transformers |
| Search | FAISS and BM25; a cross-encoder for reranking |
| Calibration and statistics | scikit-learn, SciPy. Conformal sets are written here, not taken from MAPIE. |
| Records of each run | a manifest per run: settings, commit, package versions |
| Order of steps, out-of-date results | [DVC](../../dvc.yaml), checksums only |
| Same environment elsewhere | [Dockerfile](../../Dockerfile), pinned packages in `requirements/` |
| Quality | pytest, Ruff |

Not used: Qdrant (10,000 passages fit in memory, and FAISS searches them exactly), LangChain (the blueprint advises against it), FastAPI (the app only reads files), MAPIE (the conformal sets need one threshold per diagnosis and are a few lines of code), MLflow (each run writes its own manifest).

## Run the tests or the demo in Docker

```bash
docker build -t tmai .
docker run --rm tmai                                # tests, without a GPU or patient data
docker run --rm -p 127.0.0.1:8600:8600 tmai demo    # demo app at http://127.0.0.1:8600
```

## Check which results are out of date

```bash
pip install dvc      # in its own environment
dvc status
```

`dvc repro` runs what is out of date. It needs the data and a GPU. The external test is not part of it.

## Free clinical notes

No cohort here has free notes. [`notes.py`](../../tmai/data/notes.py) prepares them for a cohort that does: type, sections, masked identifiers, days from diagnosis,
duplicates, stage and dose, and section vectors tied to their place in the source. "No evidence of recurrence", "history of recurrence", "possible recurrence"
and "recurrence confirmed" stay four different facts. It is tested on invented notes only. **It is not a certified de-identification tool.**
