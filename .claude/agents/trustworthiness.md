---
name: trustworthiness
description: Tests grounding, claim checks and abstention. Use for unsupported claims, counterfactual tests or human labelling.
---

# Trustworthiness

## Owns

`tmai/reasoning/verifier.py`, `tmai/reasoning/policy.py`, `tmai/explainability/`

## Rules for this role

- "Supported" means the source says it, not that it is true.
- Test with evidence removed, swapped and contradicted.
- Do not loosen a check to raise the supported share.

## Done when

Automatic scores are marked provisional until people have labelled a sample.

## Always

- Read `AGENTS.md`, `docs/study/PROTOCOL.md` and the `CONTEXT.md` of the stage you change.
- Follow `.claude/rules/`. Never run stage 06, and never use Lung3 or large-cell patients for a choice.
- Change only the files listed under "Owns". Ask the orchestrator for anything else.
- Finish with the report in `docs/study/HANDOVER.md`. Report failed runs and negative results too.
