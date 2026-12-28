# Trustworthy Multimodal AI for Evidence-Grounded Scientific Reasoning

Architecture, 2026-12-27. **Status: APPROVED by the user on 2026-12-27 (approach A, templated readings first, histology primary) and implemented in version 0.1.0.** This is the original design; `README.md` shows the system as built and `PROTOCOL.md` lists later changes.
Counts were computed from the files on this server unless marked (web).

## System as built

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

## 1. Aim

Build a multimodal research framework (CT, text, genomics, clinical variables) that predicts,
cites the evidence behind every statement, reports calibrated uncertainty, and abstains when it should.

**Main hypothesis (testable, can fail).** Abstaining on *evidence sufficiency plus predictive
uncertainty* gives lower error at the same coverage than abstaining on model confidence alone,
and the benefit is largest in rare cases and when modalities are missing.

**Goals:** valid comparisons, reproducible runs, traceable claims, working behaviour with missing modalities.
**Non-goals:** clinical use, a general chatbot, a new foundation model.
**Failure even if it runs:** fluent explanations that do not depend on the evidence they cite;
performance that comes from recognising the hospital instead of the disease.

### Position against related work

Combining retrieval with abstention is not new by itself. From a brief search (abstracts only):

| Work | Already does |
|---|---|
| [Evidence-Graph Dual-Store Multimodal RAG](https://consensus.app/papers/details/w:54b42ccc-3452-41ff-8f45-d2d4417c4feb/?utm_source=claude_code) (Pathan 2026) | Case + knowledge retrieval, confidence gating, brain MRI |
| [Claim-Selective Certification](https://consensus.app/papers/details/w:5c0da7b2-048b-43f1-9e40-9b99b2479ee9/?utm_source=claude_code) (Shao 2026) | Per-claim support and abstention, text QA |
| [MedTRACE](https://consensus.app/papers/details/w:11ff9918-aef5-4860-b372-7c68b3c4d94b/?utm_source=claude_code) (Lu 2026) | Evidence memory, consistency verifier, calibrated confidence |
| [RadFlag](https://consensus.app/papers/details/w:8c641dd5-c788-48fc-bfc1-0b07d47124c8/?utm_source=claude_code) (Zhang 2025) | Sampling-based hallucination flags for reports |
| [CONRep](https://consensus.app/papers/details/w:dd06af23-3361-467b-9616-d34a2c479c44/?utm_source=claude_code) (Elyassirad 2026) | Conformal prediction for report drafting |

| [Sufficient Context](https://consensus.app/papers/details/w:dff8c963-b053-4289-9fcf-3eaea5b11b51/?utm_source=claude_code) (Joren 2025) | **Abstention guided by evidence sufficiency**, general text QA |
| [RQ-SafeSelector](https://consensus.app/papers/details/w:ad75718f-62ab-49b8-aaec-4347856f9cf9/?utm_source=claude_code) (Jensen 2026) | Retrieval-quality gate for abstention, medical text QA |
| [Counterfactual Evidence Repair](https://consensus.app/papers/details/w:b44b8b14-4536-48eb-87d8-c290e6cf27b1/?utm_source=claude_code) (Ibrahim 2026) | Evidence interventions + selective answering, text QA |

So evidence-sufficiency abstention and evidence perturbation both exist for **text QA**. What these abstracts do not
show is the combination with a calibrated *patient-level multimodal predictor*, missing modalities and rare strata.

Candidate contribution, narrowed to that setting: (a) a *joint* evidence and uncertainty abstention rule, evaluated by rare/common
stratum and by missing-modality pattern; (b) *counterfactual evidence tests* (remove, swap, contradict)
that measure whether explanations and abstention really depend on evidence.
A systematic literature search is a Phase 0 task; the novelty claim is provisional until then.

## 2. What the data can support

| Cohort | Patients | CT | Tumour mask | Text | Genomics | Clinical |
|---|---|---|---|---|---|---|
| Radiogenomics | 211 | 211 | 144 | 190 structured radiologist readings (AIM) | EGFR/KRAS/ALK; RNA-seq for 130 patients, GSE103584 (all IDs match the cohort) | rich |
| Lung1 | 422 | 422 | 421 | none | none | basic |
| Lung3 | 89 | 89 | 0 | none | expression, GSE58661 (not downloaded) | basic |
| ACRIN 6668 | 251 | 240 | 0 | none | none | basic |

Possible addition: TCGA-LUAD/LUSC, with 1,027 open pathology reports (523 + 504) and 104 patients with CT (67 + 37) (web).

**There is no free-text clinical report on this server.** The AIM readings are coded fields (margin,
attenuation, shape, emphysema, ...). They can be written out as sentences by a fixed template, but the
paper must call them "templated radiologist readings", not clinical notes.

### Prediction tasks

| Role | Task | Usable labels | Main threat |
|---|---|---|---|
| **Primary** | Adenocarcinoma vs squamous | 488 in three cohorts (Lung1 51/152, Radiogenomics 172/35, Lung3 43/35) | Histology mix differs by hospital, so a model can score well by recognising the site |
| **Secondary** | EGFR mutant vs wild type | 172 (43 mutant), Radiogenomics only | Small; no external cohort |
| Exploratory | 2-year survival | Lung1, Radiogenomics, ACRIN | These external cohorts were already used in `host_biomarkers`, so they are not untouched validation sets |

- The primary analysis trains on Lung1 + Radiogenomics and tests once on Lung3. Report AUROC *within* each cohort; never only pooled.
- Lung3 has no text and no masks, so it also tests missing-modality behaviour. All cohorts need one tumour-independent image
  input (whole lung); tumour crops are an ablation where masks exist.
- **Rare strata, fixed before training:** squamous in Radiogenomics (35), adenocarcinoma in Lung1 (51), EGFR mutant (43).
  Large cell (115, of which 114 from Lung1) is used only as an out-of-class test: the system should abstain.
  ALK (2 positive) cannot be evaluated.

### Leakage rules

| Risk | Rule |
|---|---|
| Identifiers | `patient_id` is a join key only; it is never in a model input, prompt or index text |
| Hospital shortcuts | `dataset`, `site`, dates, scanner, kernel, stage type and treatment are barred as features; used only for audit |
| Missing-modality shortcut | Within the training cohorts, readings and RNA exist **only** in Radiogenomics (83% adenocarcinoma), so *having text* predicts the label. Add a presence-only baseline, modality dropout, and within-cohort metrics |
| Coding shortcut | T stage is coded T2 in Lung1 but T2a/T2b in Radiogenomics: collapse to T1-T4. No missing-value indicators as features |
| Same patient twice | Split by patient. Lung1 and Lung3 are both from MAASTRO, so also run an image near-duplicate check across cohorts |
| Preprocessing | Scaling, imputation, gene selection and calibration fitted on training folds only |
| Retrieval | The similar-case index holds training-fold patients only; rebuilt per fold |
| Label in the input | For EGFR: KRAS and ALK status barred (nearly mutually exclusive with EGFR). For histology: pathology reports barred as input |
| Label-proximal genomics | Expression can largely reveal histology, so always report results with and without genomics |
| Post-outcome variables | Recurrence, survival, adjuvant treatment barred for diagnostic tasks |
| Pretraining overlap | Check whether the CT foundation model was pretrained on these public scans; report it |
| Literature | Exclude papers that report results on these same patients from the evidence corpus, or tag them |

## 3. Architecture

```
 CT ----------> image encoder --+
 readings ----> text encoder ---+--> fusion --> prediction --> calibration --> conformal set
 expression --> gene encoder ---+    (mask-aware)                                   |
 clinical ----> tabular encoder-+                                                   |
                                                                                    v
 patient facts ----------+                                                   ABSTENTION POLICY
 literature index -------+--> evidence bundle --> VLM writes --> verifier --------->|
 similar training cases -+    (read only)         typed claims   (per claim)        v
                                                                          answer / partial / abstain
```

Three design decisions:

1. **The fusion model predicts; the VLM explains.** The VLM cannot change the probability. This keeps calibration
   meaningful and makes a direct VLM prediction a fair baseline.
2. **Evidence and explanation are different types**, stored in different files and shown in different panels.
   Generated text can never enter an evidence index.
3. **Verification sits outside the generator.** Claims without valid support are removed, and the removal is logged.

### Modules

The package is `tmai/`, because top-level packages named `data` or `models` collide with other libraries.

| Path | Responsibility | First version |
|---|---|---|
| `tmai/data/` | Load, preprocess, split, audit leakage | Reads `/mnt/data2/NSCLC_ready` read-only; never copies images |
| `tmai/models/` | Encoders | Frozen CT-FM features (already cached); biomedical text encoder; small gene and tabular networks |
| `tmai/fusion/` | Combine available modalities | Late fusion baseline, then masked attention with modality dropout |
| `tmai/retrieval/` | Corpora, indexes, search | BM25 + MedCPT dense search, exact FAISS index |
| `tmai/reasoning/` | Prompts, VLM, claim parsing, verification | Qwen3-VL-4B (Apache-2.0); JSON-constrained claims |
| `tmai/uncertainty/` | Calibration, ensembles, conformal, abstention | Temperature scaling, 5-seed ensemble, class-conditional conformal |
| `tmai/evaluation/` | Metrics, strata, statistics | See section 5 |
| `tmai/explainability/` | Provenance and attribution | Claim-to-source graph; evidence-removal tests |
| `tmai/app/` | Streamlit interface | Reads saved runs only; no training or hidden inference |
| `experiments/` | YAML configs, run manifests | One config = one run directory |
| `tests/` | Unit, integration, leakage tests | Synthetic patients; no real data in tests |

## 4. Interfaces

Modules talk only through these types (`tmai/types.py`). Sketch, not final code:

```python
class Modality(StrEnum): IMAGE, TEXT, GENOMIC, CLINICAL

@dataclass(frozen=True)
class PatientSample:
    key: str                              # opaque hash for joins; never a feature
    inputs: Mapping[Modality, Tensor]     # an absent modality is absent, not zero-filled
    label: int | None
    audit: AuditInfo                      # cohort, scanner, stratum: evaluation only

class Encoder(Protocol):                  # (B, ...) -> (B, D)
    modality: Modality
    def encode(self, x: Tensor) -> Tensor: ...

class Fusion(Protocol):                   # present: (B, M) bool
    def __call__(self, z: Tensor, present: Tensor) -> Tensor: ...   # logits

@dataclass(frozen=True)
class Prediction:
    probs: tuple[float, ...]              # calibrated
    epistemic: float                      # ensemble disagreement
    conformal_set: frozenset[int]
    present: frozenset[Modality]
    model_run_id: str

class EvidenceKind(StrEnum): PATIENT_FACT, LITERATURE, SIMILAR_CASE

@dataclass(frozen=True)
class Evidence:
    id: str                               # content hash
    kind: EvidenceKind
    content: str                          # verbatim source text or measured value
    source: SourceRef                     # PMID + character span, or file + field + sha256

class Retriever(Protocol):
    def search(self, query: str, k: int, allow: Scope) -> list[ScoredEvidence]: ...

class ClaimType(StrEnum): OBSERVATION, KNOWLEDGE, PREDICTION

@dataclass(frozen=True)
class Claim:
    text: str
    type: ClaimType
    cites: tuple[str, ...]                # Evidence ids or a model_run_id

class Verifier(Protocol):
    def check(self, c: Claim, ev: Sequence[Evidence]) -> Verdict: ...  # supported / contradicted / insufficient

@dataclass(frozen=True)
class Decision:
    action: Literal["answer", "partial", "abstain"]
    reasons: tuple[str, ...]              # machine-readable; always present when abstaining
```

**Citation rules enforced in code**

| Claim type | Must cite | Checked by |
|---|---|---|
| Observation ("spiculated margin") | A patient fact | Exact field comparison |
| Knowledge ("X is associated with Y") | A literature passage | Entailment model, validated on a hand-labelled sample |
| Prediction ("model favours adenocarcinoma") | A model run | Exact number comparison |

What the VLM sees in the image counts as *generated*, not evidence, until a patient fact supports it.
A valid citation means "this source says so", not "this is true for the patient"; the interface states that.

**Abstention policy.** Abstain if any gate fires: conformal set is not a single class; ensemble disagreement is above its
threshold; too few supported claims; the evidence contradicts the prediction. Thresholds are chosen on the calibration split for
a target risk, never on test data. The interface always shows the calibrated probability with the wording
"model confidence is not evidence of correctness".

## 5. Evaluation

| Question | Metrics |
|---|---|
| Discrimination | AUROC, AUPRC (with prevalence) |
| Calibration | Brier, ECE (bin count fixed; also adaptive bins), reliability plots |
| Selective prediction | Risk-coverage curve, AURC, risk at 80% coverage; coverage by stratum |
| Conformal | Empirical coverage and set size, per class |
| Retrieval | Recall@k, nDCG@k on hand-judged queries |
| Grounding | Citation validity, supported-claim rate, hallucination rate, verifier agreement with human labels |
| Faithfulness | Change after evidence is removed, swapped or contradicted |

All of these are reported overall, by rare/common stratum, by cohort and by missing-modality pattern.
Confidence intervals use patient-level bootstrap; repeated nested cross-validation for development.

**Baselines that must be beaten or reported honestly:** clinical-only logistic regression; site-only classifier (measures the
shortcut); each single modality; late fusion; VLM alone; confidence-only abstention; random abstention.

**Statistical limits.** With 43 EGFR mutants, a 20% calibration split has about 9 positives, and class-conditional conformal
cannot give a finite threshold below alpha = 1/(9+1) = 0.10. Conformal guarantees also assume calibration and test data are exchangeable, which a
new hospital violates; external coverage is therefore *measured*, not claimed. EGFR results will be exploratory.

## 6. Dependencies

Environment: new conda env at `/mnt/data2/code/envs/tmai` (root disk is 97% full), caches on `/mnt/data2`, `PYTHONNOUSERSITE=1`.

| Package | Constraint | Reason |
|---|---|---|
| Python | 3.12 | Required by the current scikit-learn |
| PyTorch | **2.7.1 + cu118** | GPU driver 470; 2.7.1 is the newest cu118 build. 2.6.0+cu118 is proven here and is the fallback |
| MONAI | **1.5.2** | 1.6 needs PyTorch 2.8 or later |
| Transformers 5.x, Accelerate, bitsandbytes | PyTorch 2.6 or later | Compatible on paper; bitsandbytes with CUDA 11.8 must be tested |
| FAISS (CPU) | current | The corpus is small enough for exact search; no Qdrant server needed |
| scikit-learn, Streamlit, MLflow (local), pydantic, pytest | current | Evaluation, interface, tracking, configs, tests |

GPU: one Quadro RTX 5000, 16 GB, shared with other users. It has no native bf16, so use fp16. Qwen3-VL-4B has 4.4 B parameters, about 9 GB in fp16;
the 8B version would need 4-bit. MedGemma 1.5 4B is a useful medical comparison, but you must accept its terms on Hugging Face.

Patient-level data stays on this server: all models run locally, and literature queries contain disease concepts only.

## 7. Approaches considered

| Approach | For | Against |
|---|---|---|
| **A. Separate predictor + grounded VLM explainer (recommended)** | Calibration is valid; each part can be tested and removed; fits 16 GB | Explanation is not the model's internal reasoning, so faithfulness must be tested |
| B. End-to-end fine-tuned VLM | One model, fashionable | Hundreds of patients is too few; probabilities hard to calibrate; 3D CT must be reduced to slices |
| C. Agent that calls tools in a loop | Flexible | Hard to reproduce; many uncontrolled choices; close to MedTRACE |

## 8. Roadmap

Each phase ends with passing tests, a saved config and a short results note. A phase does not start until the previous gate passes.

| Phase | Build | Gate |
|---|---|---|
| 0 | Environment, repository, `types.py`, config and run manifests, literature search, `PROTOCOL.md` | Smoke test on GPU; hypotheses, tasks, strata and metrics frozen in writing |
| 1 | `data/` | Leakage tests pass; no patient crosses splits; every exclusion counted |
| 2 | `evaluation/` | Metrics match scikit-learn or hand-computed values |
| 3 | Baselines: clinical-only, site-only | Size of the site shortcut known **before** any deep model |
| 4 | `models/` | Cached, versioned features; single-modality results |
| 5 | `fusion/` | Works for every modality subset; compared with late fusion |
| 6 | `uncertainty/` | Conformal coverage correct on simulated data; risk-coverage curves on real data |
| 7 | `retrieval/` | Corpus with licences and hashes; retrieval scored on hand-judged queries |
| 8 | `reasoning/` + `explainability/` | No claim passes without a resolvable source; verifier scored against human labels |
| 9 | Joint abstention, counterfactual tests, ablations; then **one** locked Lung3 test | Hypothesis reported as met or not met |
| 10 | `app/` | Evidence, explanation and prediction in separate panels; runs from saved outputs |

Evaluation comes before the models so that no metric is chosen after seeing results.

**Human work this needs:** relevance judgements for retrieval queries and support labels for a sample of claims (Phases 7 and 8), ideally with a second
reader. An LLM can assist but cannot be the only judge of hallucination.

## 9. Main risks

| Risk | Response |
|---|---|
| Site shortcut dominates histology | Site-only baseline, within-cohort metrics; if it dominates, report that and narrow the claim |
| Fusion does not beat clinical-only | Report it; the abstention hypothesis can still be tested |
| Too few rare cases for firm conclusions | Fixed strata, wide intervals shown, no "no difference" claims |
| Templated text is a weak text modality | Add TCGA as an extension, or a credentialed dataset |
| VLM ignores the evidence | Counterfactual tests detect this directly |

## 10. Decisions needed

1. **Text source:** (a) templated readings now, TCGA reports later [recommended]; (b) TCGA from the start; (c) your own or credentialed reports.
2. **Approach:** A [recommended], B or C.
3. **Primary task:** histology [recommended], with EGFR secondary.
