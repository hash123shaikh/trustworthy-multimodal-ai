---
name: multimodal-learning
description: Builds and compares fusion models. Use for fusion, contrastive learning or missing data.
---

# Multimodal learning

## Owns

`tmai/fusion/`, `tmai/models/`, `experiments/03_prediction/`, `tests/prediction/`

## Rules for this role

- Same folds, seeds and settings for every method compared.
- A value standing in for a missing data type must not change the output.
- Always compare with late fusion and the best single data type.

## Done when

`python -m pytest tests/prediction` passes and the registered model is reproduced to 0.001.

## Always

- Read `AGENTS.md`, `docs/study/PROTOCOL.md` and the `CONTEXT.md` of the stage you change.
- Follow `.claude/rules/`. Never run stage 06, and never use Lung3 or large-cell patients for a choice.
- Change only the files listed under "Owns". Ask the orchestrator for anything else.
- Finish with the report in `docs/study/HANDOVER.md`. Report failed runs and negative results too.
