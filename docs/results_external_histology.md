# External test: histology

Run once at commit `5b530b3ecdb58f3b0d2e57eb2f9ec609ea47f228`. Lung3, n = 78. CT, sex, T and N only: no text, genes or age.

**H1 NOT MET externally: the 95% CI includes 0.**

| model | n | positive | auroc | auroc_low | auroc_high | auprc | brier | ece | ece_adaptive | error |
|---|---|---|---|---|---|---|---|---|---|---|
| attention fusion | 78 | 43 | 0.632 | 0.501 | 0.749 | 0.650 | 0.232 | 0.068 | 0.121 | 0.359 |
| late fusion | 78 | 43 | 0.613 | 0.488 | 0.736 | 0.649 | 0.238 | 0.037 | 0.138 | 0.385 |

## Selective prediction

| selector | AURC | CA-AURC | risk at 80% |
|---|---|---|---|
| confidence | 0.347 | 0.356 | 0.371 |
| joint | 0.327 | 0.310 | 0.355 |
| disagreement | 0.341 | 0.360 | 0.371 |
| evidence | 0.293 | 0.308 | 0.355 |

Joint minus confidence-only (negative = better):

| measure | estimate | low | high | n |
|---|---|---|---|---|
| AURC | -0.020 | -0.087 | 0.041 | 78 |
| CA-AURC | -0.047 | -0.107 | 0.005 | 78 |

## Share of patients on whom the system abstains

Threshold: 80% coverage of development patients. Large cell (n = 115) is neither class, so every answer is wrong. 114 of them come from Lung1, so compare them with in-class Lung1 patients, not with 20%.

| selector | large cell | Lung1, in class (comparator) | Lung3 | Radiogenomics, in class |
|---|---|---|---|---|
| confidence | 0.360 | 0.300 | 0.364 | 0.101 |
| joint | 0.343 | 0.266 | 0.338 | 0.135 |
| disagreement | 0.297 | 0.305 | 0.308 | 0.097 |
| evidence | 0.268 | 0.236 | 0.244 | 0.164 |

## Conformal coverage (target 0.90, not guaranteed in a new hospital)

| true class | patients | coverage |
|---|---|---|
| 0 | 35 | 0.800 |
| 1 | 43 | 0.953 |
