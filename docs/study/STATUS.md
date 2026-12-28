# Roadmap and status

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/roadmap-dark.svg">
  <img alt="Roadmap and status: Each phase ends with a gate. The next phase starts only when the gate is passed." src="../images/roadmap-light.svg">
</picture>

All planned phases are complete. The external test was run once, at commit 5b530b3, and must not be run again.

Left for people to do:
1. Fill in `labelling/retrieval.csv` and `labelling/claims.csv` (guide: `labelling/README.md`), then
   `python experiments/04_evidence/labelling.py --config experiments/configs/histology.yaml --score`.
2. Decide whether to extend with TCGA (more patients with CT, pathology text and genes) before writing a paper.
3. Decide whether to test the method on a second cohort with a time-based outcome ([rules for the outcome](datasets.md#outcome)).
