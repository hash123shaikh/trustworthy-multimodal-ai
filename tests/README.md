# Tests

*Each test guards against a way this study could quietly go wrong.*

```bash
python -m pytest                # about a minute, synthetic data only
python -m pytest -m realdata    # needs the cohorts and finished runs
```

| Folder or file | Checks |
|---|---|
| `data/` | patient splits, leakage, preparation of scans, readings, RNA and notes |
| `prediction/` | fusion with missing data, baselines, encoders, explanations of the model |
| `evidence/` | search, prompts, claim checker, citations |
| `evaluation/` | metrics against known answers |
| `pipeline/` | the stages together, and the lock on the external test |
| `app/` | demo files, web server, no real patient in public files |
| `test_docs.py` | links, folder guides, Docker and DVC files |
| `test_core.py`, `test_env.py` | shared types, settings and environment |

---

Up: [project](../README.md) · Tested code: [tmai](../tmai/README.md), [experiments](../experiments/README.md)
