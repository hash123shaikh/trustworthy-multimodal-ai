# Retrieval: find papers and similar patients

<img src="../../docs/images/strip-4.svg" width="100%" alt="The patient's journey in seven stops. This folder: evidence.">

*Ten thousand passages, one question. Which eight are worth reading?*

The search half of the RAG system. It never sees the prediction when choosing papers. Explained step by step in [rag.md](../../docs/architecture/rag.md).

- **In:** patient facts and PubMed abstracts
- **Out:** passages with their PubMed ID, literature support, similar training patients
- **Used by:** stage [04](../../experiments/04_evidence/README.md)

## Files

| File | What it does |
|---|---|
| [`cases.py`](cases.py) | Similar training patients. Labels are visible only for the fold's training patients |
| [`corpus.py`](corpus.py) | PubMed abstracts as citable passages. Queries hold disease concepts only, never patient data |
| [`facts.py`](facts.py) | Patient facts as evidence, and what the literature says about each fact |
| [`index.py`](index.py) | Hybrid search: BM25 + dense vectors, joined by reciprocal rank |
| [`reliability.py`](reliability.py) | Can this search be trusted? A small model learned from questions whose right article is known |
| [`rerank.py`](rerank.py) | Second look at the best candidates: a cross-encoder reads the question and each passage together |

## Models used

`ncbi/MedCPT-Query-Encoder` and `ncbi/MedCPT-Article-Encoder` for the search. `ncbi/MedCPT-Cross-Encoder` only in later comparisons.

---

← [uncertainty](../uncertainty/README.md) · Up: [tmai](../README.md) · [reasoning](../reasoning/README.md) →
