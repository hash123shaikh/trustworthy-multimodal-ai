# Results

Research software, not for clinical use. Numbers come from the generated reports in `docs/results/`. The protocol and every change to it are in `PROTOCOL.md`.

## Answer to the main question

**Checking a prediction against retrieved evidence did not measurably improve abstention.**

| Joint minus confidence-only selector | n | AURC change (negative = better) | 95% CI | H1 |
|---|---|---|---|---|
| Histology, development | 410 | -0.005 | -0.027 to 0.020 | not met |
| Histology, Lung3, run once | 78 | -0.020 | -0.087 to 0.041 | not met |
| EGFR, exploratory | 172 | +0.075 | 0.023 to 0.129 | not met, worse |

Before the claim checker was tightened, the histology development result was -0.004 (-0.027 to 0.021).

**Rare cases (H2):** on development patients the rare-common error gap at 80% coverage grew by 0.059 (0.006 to 0.118). This is suggestive only: 31 errors in 62 answered rare cases against 29 in 65, and the interval includes 0 at 60% and 90% coverage.

## Prediction (AUROC, within hospital)

| | Lung1 | Radiogenomics | Lung3 (external) |
|---|---|---|---|
| Histology, fusion | 0.58 (0.49 to 0.67) | 0.91 (0.84 to 0.97) | 0.63 (0.50 to 0.75) |
| EGFR, fusion | - | 0.81 (0.72 to 0.89) | - |

- Gene expression (0.97) and radiologist readings (0.74) carry the histology signal. Only Radiogenomics has them.
- CT features are weak: 0.50 and 0.62 for whole lungs. A box around the tumour is no clear improvement (0.58 and 0.53).
- Hospital identity alone scores 0.78 on pooled data and about 0.5 within each hospital. Do not quote pooled AUROC as performance.
- With shuffled labels, histology scores 0.47 and 0.50 within hospitals: no sign of leakage.

## Knowing when not to answer

- The system does not recognise a cancer type it was never taught. It abstains on 34% of large-cell patients, against 27% of ordinary patients from the same hospital (joint selector; no interval computed).
- Conformal coverage (target 0.90) hides failures when pooled. Lung1 adenocarcinoma 0.75, Radiogenomics squamous 0.83, Lung3 squamous 0.80.

## Evidence and explanations

- Literature claims follow their source. With literature removed, no literature claim was kept. With it swapped or contradicted, 0% and 2% of patients got an original claim again (60 patients).
- All kept claims cite a listed source. Ten sampled claims were traced to the exact text.
- "Supported" means the source says it. It does not mean the source is right, and it does not mean the prediction is right: the supported share was no lower for wrong predictions in histology.

## Why the evidence signals did not help (post-hoc)

- Supported fraction is almost always 1, so it separates nothing.
- Similar-case agreement mostly reflects each hospital's usual diagnosis. A control that knows only that has AURC 0.111, better than every evidence selector (joint 0.144). The apparent gain in Lung1 (-0.072) should not be credited to retrieval.
- Selectors were fitted on about 66 patients per fold. This study cannot rule out small benefits.

## Later comparisons (exploratory)

Added on 2026-12-28 after all results above were known, on development patients only. The plan was committed before anything was computed (`PROTOCOL.md`).
They do not change the answers above. There are many comparisons and no correction for that.

**Does retrieval uncertainty help to spot wrong predictions?** Error-detection AUROC: 0.5 is chance.

| | Patients (errors) | None | Predictive | Retrieval | Both | Both minus predictive (95% CI) |
|---|---|---|---|---|---|---|
| Histology | 410 (96) | 0.50 | 0.67 | 0.67 | 0.69 | +0.023 (-0.032 to 0.083) |
| EGFR | 172 (36) | 0.50 | 0.73 | 0.57 | 0.66 | -0.075 (-0.140 to -0.014), worse |

- **Rare patients are the weak point.** Predictive uncertainty does not find their errors: 0.47 in histology (86 patients), 0.38 in EGFR (43). Both are no better than chance.
- In EGFR, retrieval signals moved the rare patients from 0.38 to 0.52 (+0.134, 0.013 to 0.253). That is still chance level, and it cost accuracy for common patients (0.94 to 0.80).
- Adding distance from the training patients and missing data gave no clear gain (histology +0.027, -0.030 to 0.086).
- Missing data and search stability look useful alone in histology (0.69 and 0.70), but both can act as markers of the hospital.

**Do other fusion methods predict better?** No clear difference. The largest is contrastive fusion in histology: +0.019 (-0.003 to 0.044), with more wrong predictions at the 0.5 threshold.
Boosted trees on clinical data are no better than logistic regression in histology (0.64 and 0.63) and not better in EGFR (0.72 and 0.76).

**Are the probabilities honest?** Not in Lung1. After temperature scaling the pooled calibration slope is 0.93 (ideal 1), but 0.18 in Lung1 and 1.35 in Radiogenomics. Isotonic calibration does not fix this.

**Is the literature search stable?** No. After rewording the question, a finding shares only 16% (histology) and 44% (EGFR) of its passages. Keyword and meaning search share about 5%.
Without human relevance labels we cannot say which search is better.

Reports: `docs/results/<task>/fusion_methods.md`, `retrieval.md` and `uncertainty.md`.

## Third set of checks (exploratory, 0.5.0)

Also planned and committed before being computed, on development patients only. They do not change the answers above. No correction for many comparisons.

**From the simplest model to the full system** (AUROC within hospitals, same patients):

| Step | Histology, 406 patients | EGFR, 170 patients |
|---|---|---|
| B1 clinical data, logistic regression | 0.62 | 0.76 |
| B2 clinical data, boosted trees | 0.64 | 0.66 |
| B3 CT, fine-tuned ResNet-18 | 0.62 | 0.62 |
| B4 CT and clinical, CNN trained here | 0.59 | 0.64 |
| B5 CT and clinical, gated fusion | 0.58 | 0.63 |
| B6 all data types, the study's model | 0.73 | 0.76 |
| B7 with retrieval votes | 0.73 | 0.76 |

- The full model beats clinical data alone in histology: +0.109 (0.030 to 0.186).
- Retrieval votes do not improve the prediction: -0.006 (-0.029 to 0.019) and -0.001 (-0.037 to 0.036).
- Joint uncertainty (B8) does not improve the decision to abstain: AURC +0.006 (-0.022 to 0.033) in histology, and +0.081 (0.028 to 0.134, worse) in EGFR.
- **For EGFR, clinical data alone do as well as the full system.** Difference +0.003 (-0.083 to 0.085). Smoking history carries most of it.

**Other encoders.** Inside the study's model, none of six image encoders is clearly better than CT-FM. The largest gain is ViT-B/16 in histology: +0.043 (-0.004 to 0.101).
Used alone, EfficientNet-B0 is better in both tasks (+0.085 and +0.110) and Swin-T in EGFR (+0.115).
Trained in one development hospital and tested in the other, no image encoder is clearly better than chance.

**What the model uses.** In Radiogenomics, genes point to the true diagnosis in 92% of patients, readings in 76%, clinical data in 67% and CT in 58%. In Lung1, CT is 59% of the total influence but right in only 58% of patients.

**Does the image model look at the tumour? No.** CT-FM maps lie on the tumour no more than chance. The fine-tuned ResNet touches it slightly more often than chance (5.0% and 1.7% in histology), but in histology a classifier with random weights does the same (5.2%).
The outlines were checked to line up with the scans. Heat maps should not be shown as explanations here.

**Passages and reranking: the best lead for a next study.**

| | Finds a known article first (400 questions) | Papers point to the true cancer type (AUROC) | Papers point to the true EGFR status (AUROC) |
|---|---|---|---|
| 3 sentences, best 8 (used in the study) | 77% | 0.56 | 0.77 |
| the same with a reranker | 82% | 0.64 (+0.078, 0.009 to 0.150) | 0.77 |
| 3 sentences, best 16 | - | 0.62 (+0.059, 0.003 to 0.119) | 0.77 |
| 5 sentences | 77% | 0.67 (+0.109, 0.051 to 0.173) | 0.78 |
| abstract sections | 78% | 0.65 (+0.085, 0.036 to 0.133) | 0.79 |
| whole abstract with a reranker | 88% | 0.63 (+0.065, -0.006 to 0.136) | 0.67 (-0.097, -0.169 to -0.031) |

- For cancer type, the study's setting was one of the weakest. This may be one reason why the literature signal did not help. It was chosen before the results were known and has not been changed.
- EGFR does not show the same gain, and what finds articles best is worst there. So no setting can be recommended yet; it needs new patients.
- The papers alone, with no training on patients, point to EGFR status (0.77) about as well as the trained model (0.76).

**A learned reliability score for the search** recognises failed searches with AUROC 0.74 (0.72 to 0.76). Added with journal variety, paper age and coverage, it does not help to spot wrong predictions:
+0.001 (-0.063 to 0.066) in histology and -0.076 (-0.143 to -0.014, worse) in EGFR.

**Is the claim checker right?** On 600 claims with known answers it kept every supported claim and let through 4 of 480 others. The true claims were copied word for word, so real claims are harder.
In the study's own histology explanations, one sentence shown to 94 patients passed with a score of 0.501, where the limit is 0.5. Without its full stop it fails. Passes near the limit should not be trusted.
An explanation with every claim supported still came with a wrong prediction in 24% (histology) and 18% (EGFR) of patients.

Reports: `docs/results/<task>/ladder.md`, `encoders.md`, `cnn.md`, `attribution.md`, `passages.md`; `docs/results/known_item.md` and `claims.md`.

## Limits

- Claim support and retrieval quality are automatic scores, **not human-validated**. Blinded sheets are in `labelling/`.
- Lung3 has 78 patients and no readings, genes or age, so it tests mainly CT, sex and stage.
- CT-FM was pretrained on public scans that probably include these cohorts, without labels.
- "Rare" means the less common diagnosis at that hospital, not a rare disease.
- Bootstrap intervals hold fitted models fixed, so they are too narrow.
- Some choices changed after viewing development data; `PROTOCOL.md` lists each with its timing.
