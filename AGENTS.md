# Trustworthy multimodal AI: where everything is

Predicts lung cancer type from CT, readings, RNA and clinical data, explains it with cited sources, and abstains when the risk of error is high.

| Folder | One job |
|---|---|
| [`experiments/`](experiments/README.md) | the study, as numbered stages in the order they run |
| `tmai/` | the library the stages call; one sub-package per topic |
| `web/` | the case explorer; `web/data/` is public: de-identified patients, without the codes of the collections |
| [`docs/`](docs/README.md) | architecture, protocol, results |
| `tests/` | same topics as the code; synthetic data and the public case files, unless marked `realdata` |
| `requirements/` | pinned packages |
| `notebooks/` | a tour of the public results |
| `scripts/` | download helper, diagram images |
| [`.claude/`](docs/architecture/agents.md) | agent roles and rules |

## Go to

| Task | Read |
|---|---|
| run or change a stage | [`experiments/README.md`](experiments/README.md), then that stage's `README.md` |
| understand retrieval (RAG) | [`docs/architecture/rag.md`](docs/architecture/rag.md) |
| understand the whole system | [`docs/architecture/system.md`](docs/architecture/system.md) |
| set up Docker or DVC | [`docs/study/SETUP.md`](docs/study/SETUP.md) |
| quote a result | [`docs/study/RESULTS.md`](docs/study/RESULTS.md) |
| change the app | `web/app.js`, then run `tests/app/` |
| change a diagram | `web/diagrams.json`, then run `python scripts/draw_diagrams.py` |
| compare with the original 47-point plan | [`docs/study/BLUEPRINT.md`](docs/study/BLUEPRINT.md) |

## Rules

- The external test ran once. Never run it again or tune against it.
- `cache/`, `runs/`, `external/` and `labelling/` hold patient-level or downloaded data. They never enter git.
- Generated text is never evidence.
