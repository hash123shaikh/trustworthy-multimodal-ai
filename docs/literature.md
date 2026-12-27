# Literature notes

Scope: targeted searches to test the novelty claim. **Abstracts only; not a systematic review.** Source: Consensus, 2026-12-27.

| Query (short) | Returned |
|---|---|
| multimodal prediction + retrieved evidence + calibration + abstention | 20 |
| lung histology/EGFR from CT + retrieval VLM + uncertainty | 12 |
| evidence-based abstention, effect on rare classes | 12 |
| earlier single queries (evidence sufficiency, counterfactual evidence, missing modalities, subgroup gaps, conformal VLM) | 3 each |

## Closest work

| Paper | What it already does | What is left |
|---|---|---|
| [Lechuga López 2026](https://consensus.app/papers/details/w:f4eb8624-6042-44c1-943e-8a0a52bd1189/?utm_source=claude_code) | Shows uncertainty-based abstention failing on under-represented conditions, multimodal ICU | No evidence retrieval as a remedy |
| [Sufficient Context 2025](https://consensus.app/papers/details/w:dff8c963-b053-4289-9fcf-3eaea5b11b51/?utm_source=claude_code) | Evidence sufficiency guides abstention, text QA | Not patient-level or multimodal |
| [KnowGuard 2026](https://consensus.app/papers/details/w:fd61306a-3bb4-40b1-ad19-7d80302504d6/?utm_source=claude_code) | Evidence search before abstaining, clinical dialogue | Not imaging; no rare/common analysis in abstract |
| [Pathan 2026](https://consensus.app/papers/details/w:54b42ccc-3452-41ff-8f45-d2d4417c4feb/?utm_source=claude_code) | Case + knowledge retrieval with confidence gating, brain MRI | Gate uses confidence; no rare/common analysis in abstract |
| [Sağlam 2026](https://consensus.app/papers/details/w:603b4226-82ac-4068-9459-a1bcf6a2d2ef/?utm_source=claude_code) | CA-AURC; AURC hides minority rejection | Metric adopted here |
| [Lee 2021](https://consensus.app/papers/details/w:39e40643-ce86-47e4-b514-3dfe63cb743a/?utm_source=claude_code) | Selective classification can widen group gaps | Same question, no evidence signals |
| [Singh 2026](https://consensus.app/papers/details/w:d11dc3c7-31ca-41f5-a8ae-be01e4eda305/?utm_source=claude_code) | Class-conditional conformal restores minority coverage | Method adopted here |
| [LUCID 2025](https://consensus.app/papers/details/w:07aeed83-536d-4bc0-b9e1-9065a0aa4cfa/?utm_source=claude_code) | EGFR, 5,175 patients, missing modalities | We cannot compete on EGFR accuracy |
| [Chaunzwa 2021](https://consensus.app/papers/details/w:3845b2cb-9220-473c-a3b8-2e039cf29655/?utm_source=claude_code) | Histology from CT, AUC 0.71 | Realistic accuracy reference |

## Working novelty statement (provisional)

None of the abstracts found tests whether *retrieved-evidence signals* change the *rare/common gap* of abstention in a
*patient-level multimodal imaging* predictor. A full-text check of the papers above is needed before publication.
