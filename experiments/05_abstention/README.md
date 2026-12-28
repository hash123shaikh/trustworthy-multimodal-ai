# 05_abstention: decide when not to answer

One job: compare abstaining on confidence alone with abstaining on confidence plus evidence. This is the main result.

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

Up: [experiments](../README.md) | Previous: [04_evidence](../04_evidence/README.md) | Next: [06_external_test](../06_external_test/README.md)
