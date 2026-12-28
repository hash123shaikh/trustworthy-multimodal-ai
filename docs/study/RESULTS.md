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

## Limits

- Claim support and retrieval quality are automatic scores, **not human-validated**. Blinded sheets are in `labelling/`.
- Lung3 has 78 patients and no readings, genes or age, so it tests mainly CT, sex and stage.
- CT-FM was pretrained on public scans that probably include these cohorts, without labels.
- "Rare" means the less common diagnosis at that hospital, not a rare disease.
- Bootstrap intervals hold fitted models fixed, so they are too narrow.
- Some choices changed after viewing development data; `PROTOCOL.md` lists each with its timing.
