# CT input: whole lungs or tumour box (histology)

Same patients, folds and logistic model. The tumour box needs a manual outline.

| CT input | group | n | positive | auroc | auroc_low | auroc_high |
|---|---|---|---|---|---|---|
| whole lungs | pooled (hospital mix inflates AUROC) | 344 | 163 | 0.556 | 0.494 | 0.616 |
| whole lungs | cohort=lung1 | 203 | 51 | 0.491 | 0.386 | 0.588 |
| whole lungs | cohort=radiogenomics | 141 | 112 | 0.598 | 0.465 | 0.725 |
| tumour box | pooled (hospital mix inflates AUROC) | 344 | 163 | 0.611 | 0.549 | 0.673 |
| tumour box | cohort=lung1 | 203 | 51 | 0.584 | 0.492 | 0.668 |
| tumour box | cohort=radiogenomics | 141 | 112 | 0.526 | 0.414 | 0.640 |
