# Result reports

<img src="../../docs/images/strip-all.svg" width="100%" alt="The patient's journey in seven stops. This folder: all seven stops.">

*In 410 patients, the predicted cancer type was wrong for 96. Could the system tell which ones? Not better than its own confidence could. Here is every number behind that sentence.*

Written by the scripts, never by hand. They hold group totals only. A summary in plain words: [RESULTS.md](../study/RESULTS.md).

**Can it predict?**

| Question | Cancer type | EGFR | Made by stage |
|---|---|---|---|
| simple models and each data type alone | [open](histology/baselines.md) | [open](egfr/baselines.md) | [03](../../experiments/03_prediction/README.md) |
| the main model and its calibration | [open](histology/fusion.md) | [open](egfr/fusion.md) | [03](../../experiments/03_prediction/README.md) |
| scan quality and repeated scans | [open](histology/audit_images.md) | [open](egfr/audit_images.md) | [01](../../experiments/01_images/README.md) |
| does a box around the tumour help? | [open](histology/tumour_ablation.md) | - | [03](../../experiments/03_prediction/README.md) |
| other ways to combine data and to calibrate | [open](histology/fusion_methods.md) | [open](egfr/fusion_methods.md) | [03](../../experiments/03_prediction/README.md) |
| other image and text encoders | [open](histology/encoders.md) | [open](egfr/encoders.md) | [03](../../experiments/03_prediction/README.md) |
| trained CNNs and heat maps | [open](histology/cnn.md) | [open](egfr/cnn.md) | [03](../../experiments/03_prediction/README.md) |
| which data type and variable drove predictions | [open](histology/attribution.md) | [open](egfr/attribution.md) | [03](../../experiments/03_prediction/README.md) |

**Can it show its sources?**

| Question | Cancer type | EGFR | Made by stage |
|---|---|---|---|
| do explanations follow their sources? | [open](histology/counterfactual.md) | - | [04](../../experiments/04_evidence/README.md) |
| is the search stable? | [open](histology/retrieval.md) | [open](egfr/retrieval.md) | [04](../../experiments/04_evidence/README.md) |
| passage length, number and reranking | [open](histology/passages.md) | [open](egfr/passages.md) | [04](../../experiments/04_evidence/README.md) |

**Does it know when to stay silent?**

| Question | Cancer type | EGFR | Made by stage |
|---|---|---|---|
| **main result:** when to answer | [open](histology/selective.md) | [open](egfr/selective.md) | [05](../../experiments/05_abstention/README.md) |
| which uncertainty finds errors? | [open](histology/uncertainty.md) | [open](egfr/uncertainty.md) | [05](../../experiments/05_abstention/README.md) |
| from the simplest model to the full system | [open](histology/ladder.md) | [open](egfr/ladder.md) | [05](../../experiments/05_abstention/README.md) |
| the external test | [open](histology/external.md) | - | [06](../../experiments/06_external_test/README.md) |

For both tasks together: [can the search find a known article?](known_item.md) and [is the claim checker right?](claims.md)

---

← [study documents](../study/README.md) · Up: [documentation](../README.md)
