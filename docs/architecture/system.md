# System as built

```mermaid
flowchart TD
    subgraph P["1. Patient data (any type may be missing)"]
        CT["CT scan"]
        TXT["Radiologist readings"]
        RNA["RNA expression"]
        CLIN["Clinical data"]
    end
    subgraph M["2. Prediction"]
        ENC["Encoders<br/>CT-FM, MedCPT, PCA"]
        FUS["Masked attention fusion<br/>5 seeds"]
        CAL["Calibration and<br/>conformal sets"]
    end
    subgraph R["3. Evidence"]
        SIM["Similar patients<br/>training folds only"]
        FACT["Patient facts<br/>with file and field"]
        LIT["PubMed abstracts<br/>BM25 + MedCPT + FAISS"]
    end
    subgraph X["4. Explanation"]
        VLM["Qwen3-VL-4B<br/>claims with citations"]
        VER["Claim checker<br/>exact rules + entailment"]
    end
    SEL{"5. Selector:<br/>risk of error<br/>too high?"}
    ANS["Answer, evidence<br/>and checked claims"]
    ABS["Abstain, with reasons"]

    CT --> ENC
    TXT --> ENC
    RNA --> ENC
    CLIN --> ENC
    ENC --> FUS --> CAL
    ENC -->|CT features| SIM
    TXT --> FACT
    CLIN --> FACT
    CAL -->|prediction| VLM
    CT -->|key slices| VLM
    FACT --> VLM
    LIT --> VLM
    VLM --> VER
    CAL -->|confidence, disagreement| SEL
    SIM -->|agreement| SEL
    LIT -->|support margin| SEL
    VER -->|share of claims supported| SEL
    SEL -->|no| ANS
    SEL -->|yes| ABS
```

Retrieval and the language model never change the prediction.


The evidence and explanation parts are described step by step in [rag.md](rag.md). The reasons behind the design are in [design.md](design.md).
