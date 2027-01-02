# The research brief

This is the brief that set the direction of the project. The table says how the work compares with it. The section numbers are those of the brief.

Every point of a longer 47-point version is checked in [BLUEPRINT.md](BLUEPRINT.md).

| Section of the brief | Done | Different from the brief |
|---|---|---|
| 1. Objective | CT, radiology readings, RNA, clinical data, literature and similar patients | The outcome is lung cancer type and EGFR status, not two-year locoregional failure. No video: none of the cohorts has it. |
| 2. Hypotheses | all five tested | [Findings](../../README.md#research-questions-and-answers): two were not met, one is partly supported |
| 3, 4. Roles and agents | 12 role files | They were written for an AI coding assistant after the study, and are no longer kept here. |
| 5. Data | three TCIA cohorts, one GEO series, PubMed ([inventory](datasets.md)) | TCGA, GDC, cBioPortal, PubMed Central and Europe PMC are not used. |
| 6. Data engineering | cohort, missing data, duplicates, splits, leakage checks | Notes preparation is tested on invented notes, because no cohort has free notes. |
| 7. Models | six image and three text encoders compared, five kinds of fusion | No gene Transformer or pathway features: at most 127 patients have RNA. |
| 8. Retrieval | papers and similar patients, hybrid search, reranking, checked citations | No filter on publication date: scan dates in the public data are not real. |
| 9. Uncertainty | all methods listed, compared alone and together | Aleatoric uncertainty is not claimed to be separable. |
| 10. Trust | claim checks, contradiction, abstention, ablation, unfamiliar cancers | |
| 11. Evaluation | prediction, calibration, uncertainty, selective prediction | Retrieval is scored with known articles; relevance ratings by people are still missing. |
| 12. Software | PyTorch, MONAI, Transformers, FAISS, scikit-learn, Streamlit, DVC, pytest | MAPIE, FastAPI and MLflow are not used ([why](SETUP.md#software)). |
| 13. Experiments | configuration, seed, commit and package versions saved per run | Model weights are not kept; they are trained again from the seed. |
| 14. Phases | nine of ten done ([status](STATUS.md)) | Publication is open. |
| 16. Integrity | negative results kept; external test run once | |
