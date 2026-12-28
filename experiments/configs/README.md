# Settings for each task

| File | Task |
|---|---|
| [`histology.yaml`](histology.yaml) | cancer type: adenocarcinoma or squamous cell carcinoma (main task) |
| [`egfr.yaml`](egfr.yaml) | EGFR mutation: mutant or wild type (exploratory) |

A file only names what differs from the defaults in [`tmai/config.py`](../../tmai/config.py): seed, folds, folders and CT settings. An unknown setting is an error, so a typing mistake cannot pass unnoticed.

Up: [experiments](../README.md) | Next: [01_images](../01_images/README.md)
