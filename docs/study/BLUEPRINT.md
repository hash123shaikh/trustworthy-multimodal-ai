# The 47-point blueprint, point by point

The blueprint is a research plan the project owner shared. This page shows what was done with each point, and what was not.

| Status | Points |
|---|---|
| Done | 15 |
| Added in 0.4.0 | 19 |
| Partly | 11 |
| Needs a decision or people | 2 |

Everything marked "Added in 0.4.0" that is an experiment was run **after** the main results were known. It is exploratory and does not change them.

## Research design

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 1 | Research title | Done | Title of this repository. "Rare-case-aware" is not claimed, because rare cases did not improve. |
| 2 | Overall objective | Done | CT, readings, RNA, clinical data and literature. No video: none of the cohorts has it. |
| 3 | Five objectives | Done | Fusion, retrieval, uncertainty, trust and evaluation are the numbered [stages](../../experiments/CONTEXT.md). |
| 4 | Hypotheses | Done | H1 and H2 in the [protocol](PROTOCOL.md), written before training. H1 was not met. |
| 5 | What is new | Done | The three parts tested together. [Diagram](../architecture/system.md). |

## Data

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 6 | Dataset sources | Added in 0.4.0 | [Inventory](datasets.md), with sources used and not used. |
| 7 | Which datasets go together | Added in 0.4.0 | [Who has which data](datasets.md). |
| 8 | Data architecture | Added in 0.4.0 | [Five-step diagram](../architecture/system.md#data). |
| 9 | Folder structure | Partly | Same parts, arranged by study stage instead: [AGENTS.md](../../AGENTS.md). No `notebooks/`: every result comes from a script. |
| 10 | Image preparation | Done | [Image audit](../results/histology/audit_images.md). No pathology slides in this study. |
| 11 | Clinical text preparation | Partly | Readings are coded fields turned into sentences, so negation and dates are fixed by rule. No free clinical notes. |
| 12 | Genomic preparation | Done | Genes chosen and scaled on training patients only. Tested. |
| 13 | Outcome and follow-up | Needs a decision or people | Diagnosis needs no follow-up. Your two-year failure cohort would: see [the rules](datasets.md#outcome). |
| 14 | Governance and leakage | Added in 0.4.0 | [Leakage table](datasets.md#how-leakage-is-prevented) and [rules](../../.claude/rules/data-governance.md). |

## Models

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 15 | Encoders | Partly | CT-FM (3D), MedCPT and PCA, all frozen. ResNet, DenseNet, ViT, Swin and ClinicalBERT were not compared: with about 260 training patients, fine-tuning them would overfit. |
| 16 | Fusion methods | Added in 0.4.0 | Early, gated, cross-attention and contrastive: [histology](../results/histology/fusion_methods.md), [EGFR](../results/egfr/fusion_methods.md). Late: [fusion report](../results/histology/fusion.md). |

## Retrieval (RAG)

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 17 | Why RAG | Done | [RAG architecture](../architecture/rag.md). |
| 18 | Two retrieval systems | Done | Papers, and similar patients. Kept separate. |
| 19 | RAG in eight steps | Partly | All eight steps, [drawn and explained](../architecture/rag.md). Passages are three sentences, not 300 to 500 tokens, because the sources are abstracts. The entailment model does the ranking, instead of a separate reranker. |

## Uncertainty

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 20 | Four types of uncertainty | Added in 0.4.0 | Predictive, retrieval, unfamiliar patient, missing data. [Diagram](../architecture/system.md#uncertainty). |
| 21 | Uncertainty techniques | Added in 0.4.0 | Ensembles, Monte Carlo dropout, entropy, temperature, isotonic, conformal sets and Mahalanobis distance. |
| 22 | Retrieval uncertainty | Partly | Similarity, gap, contradiction, stability after rewording: [report](../results/histology/retrieval.md). Journal variety is described, not used. Paper age is not scored. |
| 23 | Joint framework | Added in 0.4.0 | Model M5 in [the uncertainty report](../results/histology/uncertainty.md). |

## Trust

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 24 | Six trust dimensions | Added in 0.4.0 | [Table below](#trust-measured). |
| 25 | Hallucination detection | Partly | Claims are kept or removed, with the reason. The five-level human benchmark waits for people to fill in the blinded sheets. |
| 26 | Abstention | Done | Answer, cautious answer or abstain, always with reasons. |
| 27 | Explainability | Partly | Sources per claim, evidence removal tests, attention weights and single-type models. No Grad-CAM or SHAP: the CT signal is too weak for a heat map to mean much. |

## Evaluation

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 28 | Baselines B1 to B8 | Partly | Logistic regression, boosted trees, single types, fusion, genes, retrieval, uncertainty. Your existing CNN is not included: it uses other patients and another outcome. |
| 29 | Metrics | Added in 0.4.0 | Sensitivity, specificity, PPV, NPV, F1, calibration slope and intercept, error-detection AUROC and AUPRC, risk at coverage. Precision@k and MRR are coded, but need human labels. |
| 30 | Rare cases | Done | Rare and common patients reported separately, with patient counts. |
| 31 | Ablations A1 to A10 | Partly | Data types, fusion, retrieval, search method, uncertainty, claim checks, hospital weighting and abstention. Passage length and number were not varied. |
| 32 | Statistical tests | Added in 0.4.0 | Paired bootstrap and McNemar. DeLong and decision curves are coded and tested but not reported; a decision curve needs a treatment decision. |
| 33 | External validation | Done | Lung3, run once. [TRIPOD+AI items](REPORTING.md). |

## Agents and project set-up

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 34 | Agent organisation | Added in 0.4.0 | [Diagram](../architecture/agents.md). |
| 35 | Agent responsibilities | Added in 0.4.0 | 12 role files in [`.claude/agents/`](../architecture/agents.md). |
| 36 | How agents communicate | Added in 0.4.0 | [13-item report](HANDOVER.md). One owner per file. |
| 37 | Claude Code configuration | Added in 0.4.0 | Agents, five rule files and `.claude/settings.json`, which blocks the closed external test. |
| 38 | Milestones | Added in 0.4.0 | [Roadmap and status](STATUS.md). |
| 39 | Phase gates | Added in 0.4.0 | [Roadmap and status](STATUS.md). |
| 40 | Compute and software | Partly | PyTorch, FAISS, Transformers, scikit-learn and MLflow on one 16 GB GPU. No Docker or DVC: checksums are stored in each run. |

## Papers and the key experiment

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 41 | Possible papers | Needs a decision or people | The negative result can be written up now. A stronger claim needs more patients. |
| 42 | The most important experiment | Added in 0.4.0 | No uncertainty, predictive, retrieval, or both. No clear gain in histology, worse in EGFR: [histology](../results/histology/uncertainty.md), [EGFR](../results/egfr/uncertainty.md). |
| 43 | Master agent prompt | Added in 0.4.0 | `.claude/agents/master-orchestrator.md`, with the rules. |
| 44 | First commands | Done | [README](../../README.md). |

## Principles

| # | Point | Status | Where, or why not |
|---|---|---|---|
| 45 | Five things not to compromise | Done | The language model never predicts. Test patients are never in the search. Explanation is not trust. More than AUROC is reported. Follow-up rules wait for your cohort. |
| 46 | Order of work | Partly | Followed, except the first step: reproducing your existing CNN on your own cohort. |
| 47 | Reference resources | Done | [Related work](literature.md). |

## Trust, measured

| Dimension | Measured by | Finding |
|---|---|---|
| Reliable | AUROC within hospital | 0.58 to 0.91, depending on the hospital |
| Calibrated | slope, intercept, ECE | slope 0.93 pooled, but 0.18 in Lung1 ([report](../results/histology/fusion_methods.md)) |
| Grounded | claims kept after their source is removed or swapped | 0% when removed; 0% and 2% when swapped or contradicted (60 patients) |
| Robust | another hospital, a never-taught cancer | AUROC 0.63 on Lung3; abstains on only 34% of large-cell patients |
| Fair to rare cases | error gap between rare and common patients | grew by 0.059 (0.006 to 0.118) with evidence checks |
| Knows its limits | error score as more patients are answered | no measurable gain from evidence checks |
