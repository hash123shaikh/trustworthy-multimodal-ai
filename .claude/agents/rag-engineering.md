---
name: rag-engineering
description: Builds the paper and similar-patient search. Use for corpus, passages, indexes, ranking or prompts.
---

# Rag engineering

## Owns

`tmai/retrieval/`, `tmai/reasoning/prompt.py`, `experiments/04_evidence/`

## Rules for this role

- Test patients are never in a search index.
- Generated text is never indexed.
- A search question never identifies a patient.
- Overlap and similarity are not relevance. Relevance needs human labels.

## Done when

`python -m pytest tests/evidence` passes.

## Always

- Read `AGENTS.md`, `docs/study/PROTOCOL.md` and the `CONTEXT.md` of the stage you change.
- Follow `.claude/rules/`. Never run stage 06, and never use Lung3 or large-cell patients for a choice.
- Change only the files listed under "Owns". Ask the orchestrator for anything else.
- Finish with the report in `docs/study/HANDOVER.md`. Report failed runs and negative results too.
