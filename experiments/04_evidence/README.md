# 04_evidence: the RAG stage

<img src="../../docs/images/strip-4.svg" width="100%" alt="The patient's journey in seven stops. This folder: evidence.">

*The model has made its prediction. Can it name a paper that agrees?*

One job: find sources for each patient, write a cited explanation, and remove claims the sources do not support.

> **[Case 021](https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/case/histology-021)**
>
> **Kept:** "The nodule is located in the lingula."<br>
> **Removed:** ~~"Adenocarcinoma is more likely to have smooth lobe margins compared to squamous cell carcinoma."~~ The source contradicts the claim.

## Inputs
- `runs/<task>/fusion/primary.parquet` from stage 03
- `external/pubmed.jsonl`: PubMed abstracts, downloaded by `tmai/retrieval/corpus.py`
- Design: [rag.md](../../docs/architecture/rag.md)

## Run
```bash
python experiments/04_evidence/evidence.py --config C
python experiments/04_evidence/counterfactual.py --config C   # do explanations follow their sources?
python experiments/04_evidence/retrieval_check.py --config C  # exploratory: search methods and their stability
python experiments/04_evidence/known_item.py                 # exploratory: does the search find a known article?
python experiments/04_evidence/passages.py --config C        # exploratory: passage length, number, reranker (after known_item.py)
python experiments/04_evidence/claim_benchmark.py            # exploratory: is the claim checker right?
python experiments/04_evidence/labelling.py --config C        # blinded sheets for people to check
```

## Outputs
- `runs/<task>/evidence/`: explanations, removed claims, evidence signals
- `docs/results/<task>/counterfactual.md`, `retrieval.md`, `passages.md`
- `docs/results/known_item.md`, `docs/results/claims.md`
- `labelling/`: sheets for human raters

## Check
In `counterfactual.md`, no literature claim is kept once the literature is removed. People still need to fill in the labelling sheets.

---

← [03_prediction](../03_prediction/README.md) · Up: [experiments](../README.md) · [05_abstention](../05_abstention/README.md) →
