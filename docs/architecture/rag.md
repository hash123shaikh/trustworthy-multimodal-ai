# RAG architecture

Retrieval-augmented generation (RAG) means the language model writes from sources it is given, not from memory.
Here it **explains** a prediction. It never makes or changes one.

```mermaid
flowchart TD
    subgraph A["Prepare once"]
        PM["PubMed<br/>2,034 abstracts"] --> FIL["Leave out 21 papers that<br/>may use the same patients"]
        FIL --> CH["10,113 passages<br/>3 sentences each, overlapping"]
        CH --> BM[("Keyword index<br/>BM25")]
        CH --> VE[("Meaning index<br/>MedCPT + FAISS")]
    end
    subgraph B["Retrieve, for each patient finding"]
        PF["Finding, for example<br/>'internal air bronchogram'"] --> Q["Search question<br/>no patient identity"]
        Q --> H["Merge both rankings<br/>keep 8 passages, 1 per paper"]
        H --> SC["Score each passage:<br/>which diagnosis does it favour?"]
    end
    subgraph C["Generate"]
        PR["Prompt: up to 8 patient facts,<br/>up to 4 passages, the prediction,<br/>CT slices"] --> LLM["Qwen3-VL-4B writes<br/>claims with citations"]
    end
    subgraph D["Check"]
        V{"Does the cited<br/>source say this?"}
        V -->|yes| K["Shown, with its source"]
        V -->|no| X["Removed, with the reason"]
    end
    BM --> H
    VE --> H
    SC -->|most decisive passages| PR
    PF --> PR
    LLM --> V
    SC -->|literature support| S["Risk of error:<br/>answer or abstain"]
    V -->|share of claims kept| S
```

## Steps

| Step | What happens | Code |
|---|---|---|
| Collect | 7 fixed PubMed queries about diseases, never about a patient. Retracted papers are dropped. | [`corpus.py`](../../tmai/retrieval/corpus.py) |
| Split | Windows of 3 sentences, moving 2 at a time. The text is never rewritten, and each passage keeps its PubMed ID and character positions. | [`corpus.py`](../../tmai/retrieval/corpus.py) |
| Index | BM25 finds exact words. MedCPT vectors in FAISS find similar meaning. The search is exact, not approximate. | [`index.py`](../../tmai/retrieval/index.py) |
| Search | The top 50 of each list are merged by reciprocal rank. The best 8 stay, at most 1 per paper. | [`index.py`](../../tmai/retrieval/index.py) |
| Score | An entailment model compares each passage with two opposite statements, one per diagnosis. The 3 most decisive passages give a margin from -1 to +1. | [`facts.py`](../../tmai/retrieval/facts.py) |
| Generate | The model must answer in JSON, cite a source for each claim, and use only the listed evidence. | [`prompt.py`](../../tmai/reasoning/prompt.py) |
| Check | Patient facts must match exactly. Literature claims must be entailed by the cited passage (probability of at least 0.5). | [`verifier.py`](../../tmai/reasoning/verifier.py) |
| Decide | Literature support and the share of kept claims are two of the five signals for the risk of error. | [`policy.py`](../../tmai/reasoning/policy.py) |

Similar past patients are a second kind of retrieval ([`cases.py`](../../tmai/retrieval/cases.py)). Only training patients can be found.
Their agreement is a signal for the risk of error; they are not put in the prompt.

## Safeguards

- **Generated text can never become a source.** The index accepts only passages with a PubMed ID.
- **Passages are chosen without looking at the prediction,** so the search cannot pick only sources that agree.
- **Passages are treated as data.** Text that looks like an instruction to the model is dropped before the prompt.
- **A changed abstract is refused.** Each has a stored checksum.

## Does it work?

| Question | Finding |
|---|---|
| Do explanations follow their sources? | Yes, in 60 tested patients. Without literature, no literature claim was kept. With swapped literature, no original claim came back. |
| Does RAG improve the decision to abstain? | **No measurable benefit.** See [RESULTS.md](../study/RESULTS.md). |
| Does retrieval find the best papers? | **Not yet known.** This needs people to judge the results. The blinded sheets are ready but not filled in. |

"Supported" means the source says it. It does not mean the source, or the prediction, is right.
