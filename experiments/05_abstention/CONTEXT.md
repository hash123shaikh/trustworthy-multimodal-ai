# 05_abstention: decide when not to answer

One job: compare abstaining on confidence alone with abstaining on confidence plus evidence. This is the main result.

## Inputs
- `runs/<task>/evidence/signals.parquet` from stage 04
- `runs/<task>/fusion/primary.parquet` from stage 03

## Run
```bash
python experiments/05_abstention/selective.py --config C
python experiments/05_abstention/uncertainty.py --config C   # exploratory; needs compare_fusion.py and retrieval_check.py first
```

## Outputs
- `runs/<task>/selective/`
- `docs/results/<task>/selective.md`

## Check
The report states whether the main hypothesis was met, with its interval.
