# 05_abstention: decide when not to answer

<img src="../../docs/images/strip-5.svg" width="100%" alt="The patient's journey in seven stops. This folder: answer or not.">

*The hardest sentence for a machine: "I don't know." This is where it learns when to say it.*

One job: compare abstaining on confidence alone with abstaining on confidence plus evidence. This is the main result.

> **[Case 087](https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/case/histology-087):** the estimated risk of error is 38% and the limit is 33%, so the system stays silent. Its guess would have been wrong.

## Inputs
- `runs/<task>/evidence/signals.parquet` from stage 04
- `runs/<task>/fusion/primary.parquet` from stage 03

## Run
```bash
python experiments/05_abstention/selective.py --config C
python experiments/05_abstention/uncertainty.py --config C   # exploratory; needs compare_fusion.py, retrieval_check.py and passages.py first
python experiments/05_abstention/ladder.py --config C        # exploratory: baselines B1 to B8; needs cnn.py and compare_fusion.py first
```

## Outputs
- `runs/<task>/selective/`
- `docs/results/<task>/selective.md`, `uncertainty.md`, `ladder.md`

## Check
The report states whether the main hypothesis was met, with its interval.

---

← [04_evidence](../04_evidence/README.md) · Up: [experiments](../README.md) · [06_external_test](../06_external_test/README.md) →
