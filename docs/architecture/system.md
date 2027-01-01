# System as built

The [app](https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/how) shows the same diagrams. Both are drawn from `web/diagrams.json`.

## System

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/system-dark.svg">
  <img alt="The whole system: Four kinds of patient data go in. An answer with its sources comes out, or no answer when the risk of error is too high." src="../images/system-light.svg">
</picture>

- Retrieval and the language model never change the prediction.
- The five signals are confidence, disagreement between the five models, agreement of similar patients, literature support, and the share of claims kept.
- Similar patients give a signal only. They are not shown to the language model.
- The system also abstains when both diagnoses stay plausible (conformal sets, target 90%).

## Contribution

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/pillars-dark.svg">
  <img alt="What is new here: Each part exists elsewhere. This study tests how they work together." src="../images/pillars-light.svg">
</picture>

The answer so far is no: see [RESULTS.md](../study/RESULTS.md).

## Data

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/data-dark.svg">
  <img alt="From raw files to a safe dataset: Every step is written down, and a patient can never be in both training and test." src="../images/data-light.svg">
</picture>

Counts, missing data and leakage safeguards: [datasets.md](../study/datasets.md).

## Uncertainty

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/uncertainty-dark.svg">
  <img alt="Four kinds of uncertainty: A model can be unsure for different reasons. The tested system uses five signals of the first two kinds. Dropout, source stability and the other two kinds were added in a later comparison." src="../images/uncertainty-light.svg">
</picture>

The tested system uses predictive and retrieval signals. Distance from the training patients and missing data were added in a later, exploratory comparison:
[histology](../results/histology/uncertainty.md), [EGFR](../results/egfr/uncertainty.md).

Retrieval is described step by step in [rag.md](rag.md). The reasons behind the design are in [design.md](design.md).
