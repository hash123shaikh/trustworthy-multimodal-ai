# Status

| Phase | State |
|---|---|
| 0-1 Environment, protocol, data, image audit | done |
| 3-4 Baselines, single modalities, tumour-box ablation | done |
| 5-6 Fusion, calibration, conformal sets, permutation check | done, both tasks |
| 7-8 Retrieval, explanations, claim checks | histology running; EGFR not started |
| 9 Selective prediction (main result) | code tested, not run |
| 9 External test | locked, not run |
| 10 App | code written, not checked in a browser |

Next command (resumes where it stopped):
`PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True python experiments/evidence.py --config experiments/data/histology.yaml`
Then: `selective.py`, `counterfactual.py`, `labelling.py`, the app, and last `external.py`, once, from a clean commit.
Set the environment variables from the README first.
