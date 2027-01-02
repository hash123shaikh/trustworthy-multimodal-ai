# The 47-point blueprint, point by point

The blueprint is a research plan the project owner shared. This page shows what was done with each point, and what was not.

| Status | Points |
|---|---|
| Done | 15 |
| Added in 0.4.0 | 19 |
| Added in 0.5.0 | 8 |
| Needs a decision or people | 5 |

Everything marked "Added" that is an experiment was run **after** the main results were known. It is exploratory and does not change them.

## Research design

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 1 | Research title | Done | Title of this repository. "Rare-case-aware" is not claimed, because rare cases did not improve. |
| 2 | Overall objective | Done | CT, readings, RNA, clinical data and literature. No video: none of the cohorts has it. |
| 3 | Five objectives | Done | Fusion, retrieval, uncertainty, trust and evaluation are the numbered [stages](../../experiments/README.md). |
| 4 | Hypotheses | Done | H1 and H2 in the [protocol](PROTOCOL.md), written before training. H1 was not met. |
| 5 | What is new | Done | The three parts tested together. [Diagram](../architecture/system.md). |

## Data

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 6 | Dataset sources | Added in 0.4.0 | [Inventory](datasets.md), with sources used and not used. |
| 7 | Which datasets go together | Added in 0.4.0 | [Who has which data](datasets.md). |
| 8 | Data architecture | Added in 0.4.0 | [Five-step diagram](../architecture/system.md#data). |
| 9 | Folder structure | Added in 0.5.0 | One folder per study stage instead of one per file type. [Which blueprint folder is where](SETUP.md), and a [notebook](../../notebooks/results_tour.ipynb). |
| 10 | Image preparation | Done | [Image audit](../results/histology/audit_images.md). No pathology slides in this study. |
| 11 | Clinical text preparation | Added in 0.5.0 | [`notes.py`](../../tmai/data/notes.py): sections, masked identifiers, dates, negation, doubt and history, duplicates, places kept. Tested on invented notes only, because no cohort has free notes. The study itself uses coded readings. |
| 12 | Genomic preparation | Done | Genes chosen and scaled on training patients only. Tested. |
| 13 | Outcome and follow-up | Needs a decision or people | Diagnosis needs no follow-up. Your two-year failure cohort would: see [the rules](datasets.md#outcome). |
| 14 | Governance and leakage | Added in 0.4.0 | [Leakage table](datasets.md#how-leakage-is-prevented). |

## Models

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 15 | Encoders | Added in 0.5.0 | Six image and three text encoders against CT-FM and MedCPT, alone, inside the fusion and across hospitals: [histology](../results/histology/encoders.md), [EGFR](../results/egfr/encoders.md). A 3D CNN from scratch and a fine-tuned ResNet-18: [histology](../results/histology/cnn.md), [EGFR](../results/egfr/cnn.md). Genes use PCA; no gene Transformer, as the blueprint advises for a small cohort. |
| 16 | Fusion methods | Added in 0.4.0 | Early, gated, cross-attention and contrastive: [histology](../results/histology/fusion_methods.md), [EGFR](../results/egfr/fusion_methods.md). Late: [fusion report](../results/histology/fusion.md). |

## Retrieval (RAG)

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 17 | Why RAG | Done | [RAG architecture](../architecture/rag.md). |
| 18 | Two retrieval systems | Done | Papers, and similar patients. Kept separate. |
| 19 | RAG in eight steps | Added in 0.5.0 | All eight steps, [drawn and explained](../architecture/rag.md). Sentences, sections and whole abstracts (about 300 to 500 tokens) and a cross-encoder reranker: [finding a known article](../results/known_item.md). Abstracts only, no full text. |

## Uncertainty

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 20 | Four types of uncertainty | Added in 0.4.0 | Predictive, retrieval, unfamiliar patient, missing data. [Diagram](../architecture/system.md#uncertainty). |
| 21 | Uncertainty techniques | Added in 0.4.0 | Ensembles, Monte Carlo dropout, entropy, temperature, isotonic, conformal sets and Mahalanobis distance. |
| 22 | Retrieval uncertainty | Added in 0.5.0 | All eight features except the check that a paper is older than the prediction: scan dates are not real in public data, so paper age is used. A [learned reliability score](../results/known_item.md) is added to [the uncertainty models](../results/histology/uncertainty.md) (M6, M7). |
| 23 | Joint framework | Added in 0.4.0 | Model M5 in [the uncertainty report](../results/histology/uncertainty.md). |

## Trust

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 24 | Six trust dimensions | Added in 0.4.0 | [Table below](#trust-measured). |
| 25 | Hallucination detection | Needs a decision or people | Five-level grading and a [600-claim benchmark with known answers](../results/claims.md) are done, with citation and prediction checks. **People still have to rate the blinded sheets.** |
| 26 | Abstention | Done | Answer, cautious answer or abstain, always with reasons. |
| 27 | Explainability | Added in 0.5.0 | Grad-CAM checked against tumour outlines ([CNN report](../results/histology/cnn.md)), exact Shapley values per data type and variable ([histology](../results/histology/attribution.md), [EGFR](../results/egfr/attribution.md)), source per claim, evidence removal. |

## Evaluation

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 28 | Baselines B1 to B8 | Needs a decision or people | All eight steps on the same patients: [histology](../results/histology/ladder.md), [EGFR](../results/egfr/ladder.md). B4 is a CNN trained for this study. **Your own CNN is not included:** it needs your code and patients. |
| 29 | Metrics | Added in 0.4.0 | Sensitivity, specificity, PPV, NPV, F1, calibration slope and intercept, error-detection AUROC and AUPRC, risk at coverage. Precision@k and MRR are coded, but need human labels. |
| 30 | Rare cases | Done | Rare and common patients reported separately, with patient counts. |
| 31 | Ablations A1 to A10 | Added in 0.5.0 | [Table below](#ablations). |
| 32 | Statistical tests | Added in 0.4.0 | Paired bootstrap and McNemar. DeLong and decision curves are coded and tested but not reported; a decision curve needs a treatment decision. |
| 33 | External validation | Done | Lung3, run once. [TRIPOD+AI items](REPORTING.md). |

## Agents and project set-up

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 34 | Agent organisation | Added in 0.4.0 | Written for an AI coding assistant after the study. No longer kept here. |
| 35 | Agent responsibilities | Added in 0.4.0 | 12 role files, written for an AI coding assistant after the study. No longer kept here. |
| 36 | How agents communicate | Added in 0.4.0 | [13-item report](HANDOVER.md). One owner per file. |
| 37 | Claude Code configuration | Added in 0.4.0 | Written for an AI coding assistant after the study. No longer kept here. |
| 38 | Milestones | Added in 0.4.0 | [Roadmap and status](STATUS.md). |
| 39 | Phase gates | Added in 0.4.0 | [Roadmap and status](STATUS.md). |
| 40 | Compute and software | Added in 0.5.0 | [Computer and software](SETUP.md). Docker image tested without a GPU or patient data; DVC tracks the order of steps with checksums only. |

## Papers and the key experiment

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 41 | Possible papers | Needs a decision or people | The negative result can be written up now. A stronger claim needs more patients. |
| 42 | The most important experiment | Added in 0.4.0 | No uncertainty, predictive, retrieval, or both. No clear gain in histology, worse in EGFR: [histology](../results/histology/uncertainty.md), [EGFR](../results/egfr/uncertainty.md). |
| 43 | Master agent prompt | Added in 0.4.0 | Written for an AI coding assistant after the study. No longer kept here. |
| 44 | First commands | Done | [README](../../README.md). |

## Principles

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 45 | Five things not to compromise | Done | The language model never predicts. Test patients are never in the search. Explanation is not trust. More than AUROC is reported. Follow-up rules wait for your cohort. |
| 46 | Order of work | Needs a decision or people | Followed, except the first step: reproducing your existing CNN on your own cohort. |
| 47 | Reference resources | Done | [Related work](literature.md). |

## Ablations

| | Comparison | Where |
|---|---|---|
| A1 | image only or multimodal | [ladder](../results/histology/ladder.md), [fusion](../results/histology/fusion.md) |
| A2 | early, late or gated fusion | [fusion methods](../results/histology/fusion_methods.md) |
| A3 | without or with retrieval | ladder, B7 against B6 |
| A4 | meaning, keyword or hybrid search | [known articles](../results/known_item.md) |
| A5 | without or with a reranker | [known articles](../results/known_item.md), [passages](../results/histology/passages.md) |
| A6 | without or with uncertainty | [uncertainty](../results/histology/uncertainty.md), M1 to M7 |
| A7 | prediction uncertainty or joint | uncertainty, M4 against M2 |
| A8 | without or with citation checks | [claims](../results/claims.md) |
| A9 | without or with balancing weights | [fusion](../results/histology/fusion.md) |
| A10 | without or with abstention | ladder, error by share answered |
| | number of passages, passage length, abstention limit | passages, ladder |

## Trust, measured

| Dimension | Measured by | Finding |
|---|---|---|
| Reliable | AUROC within hospital | 0.58 to 0.91, depending on the hospital |
| Calibrated | slope, intercept, ECE | slope 0.93 pooled, but 0.18 in Lung1 ([report](../results/histology/fusion_methods.md)) |
| Grounded | claims kept after their source is removed or swapped | 0% when removed; 0% and 2% when swapped or contradicted (60 patients) |
| Robust | a separate dataset, a never-taught cancer | AUROC 0.63 on Lung3; abstains on only 34% of large-cell patients |
| Fair to rare cases | error gap between rare and common patients | grew by 0.059 (0.006 to 0.118) with evidence checks |
| Knows its limits | error score as more patients are answered | no measurable gain from evidence checks |
