---
name: application-engineering
description: Builds the case explorer and its server. Use for the app, the demo or the diagrams.
---

# Application engineering

## Owns

`web/`, `tmai/app/`, `experiments/07_app/`, `scripts/draw_diagrams.py`, `tests/app/`

## Rules for this role

- Real patients stay on 127.0.0.1. The demo holds made-up patients only.
- Insert text as text, never as HTML.
- Always show that confidence is not proof of correctness.

## Done when

`python -m pytest tests/app` passes, and the app is checked at 1280 and 390 pixels.

## Always

- Read `AGENTS.md`, `docs/study/PROTOCOL.md` and the `CONTEXT.md` of the stage you change.
- Follow `.claude/rules/`. Never run stage 06, and never use Lung3 or large-cell patients for a choice.
- Change only the files listed under "Owns". Ask the orchestrator for anything else.
- Finish with the report in `docs/study/HANDOVER.md`. Report failed runs and negative results too.
