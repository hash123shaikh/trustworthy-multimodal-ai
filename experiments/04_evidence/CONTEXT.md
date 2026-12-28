# 04_evidence: the RAG stage

One job: find sources for each patient, write a cited explanation, and remove claims the sources do not support.

## Inputs
- `runs/<task>/fusion/primary.parquet` from stage 03
- `external/pubmed.jsonl`: PubMed abstracts, downloaded by `tmai/retrieval/corpus.py`
- Design: `docs/architecture/rag.md`

## Run
```bash
python experiments/04_evidence/evidence.py --config C
python experiments/04_evidence/counterfactual.py --config C   # do explanations follow their sources?
python experiments/04_evidence/retrieval_check.py --config C  # exploratory: search methods and their stability
python experiments/04_evidence/labelling.py --config C        # blinded sheets for people to check
```

## Outputs
- `runs/<task>/evidence/`: explanations, removed claims, evidence signals
- `docs/results/<task>/counterfactual.md`
- `labelling/`: sheets for human raters

## Check
In `counterfactual.md`, no literature claim is kept once the literature is removed. People still need to fill in the labelling sheets.
