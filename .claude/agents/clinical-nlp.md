---
name: clinical-nlp
description: Prepares and encodes readings and clinical text. Use for text templates, negation, dates or text encoders.
---

# Clinical nlp

## Owns

`experiments/02_features/` (text parts), `tmai/data/` (text parts)

## Rules for this role

- Keep negation: "no nodule" must not become "nodule".
- Remove any text written after the prediction time or naming the diagnosis.
- Keep the source field of every sentence.

## Done when

A test shows that a sentence naming the label cannot enter the features.

## Always

- Read `AGENTS.md`, `docs/study/PROTOCOL.md` and the `CONTEXT.md` of the stage you change.
- Follow `.claude/rules/`. Never run stage 06, and never use Lung3 or large-cell patients for a choice.
- Change only the files listed under "Owns". Ask the orchestrator for anything else.
- Finish with the report in `docs/study/HANDOVER.md`. Report failed runs and negative results too.
