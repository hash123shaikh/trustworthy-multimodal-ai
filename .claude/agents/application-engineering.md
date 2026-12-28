---
name: application-engineering
description: Builds the case explorer. Use for the app or the diagrams.
---

# Application engineering

## Owns

`web/`, `tmai/app/`, `experiments/07_app/`, `scripts/draw_diagrams.py`, `tests/app/`

## Rules for this role

- `web/data/` is public. Only stage 07 writes it, and it never holds patient codes or hashed keys. Keep credits and licences visible.
- Insert text as text, never as HTML.
- Always show that confidence is not proof of correctness.

## Done when

`python -m pytest tests/app` passes, and the app is checked at 1280 and 390 pixels.

## Always

- Read `AGENTS.md`, `docs/study/PROTOCOL.md` and the `README.md` of the stage you change.
- Follow `.claude/rules/`. Never run stage 06, and never use Lung3 or large-cell patients for a choice.
- Change only the files listed under "Owns". Ask the orchestrator for anything else.
- Finish with the report in `docs/study/HANDOVER.md`. Report failed runs and negative results too.
