# Roadmap and status

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/roadmap-dark.svg">
  <img alt="Roadmap and status: The phases in order, with the gates set for them. Phases 8 and 9 were finished while one part of phase 7, the check by people, was still open." src="../images/roadmap-light.svg">
</picture>

All planned phases are complete. The external test was run once, at commit 5b530b3, and must not be run again.

Left for people to do:
1. Fill in `labelling/retrieval.csv` and `labelling/claims.csv` (guide: `labelling/README.md`), then
   `python experiments/04_evidence/labelling.py --config experiments/configs/histology.yaml --score`.
2. Decide whether to extend with TCGA (more patients with CT, pathology text and genes) before writing a paper.
3. Say whether the existing two-year-failure CNN and its patients may be used (points 13, 28 and 46 of [the blueprint](BLUEPRINT.md)).
4. Decide whether to test the method on a second cohort with a time-based outcome ([rules for the outcome](datasets.md#outcome)).
