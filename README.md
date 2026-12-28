# Trustworthy Multimodal Scientific AI

**Evidence-Grounded Reasoning, Retrieval-Augmented Learning and Uncertainty Quantification**

[Live demo](https://hash123shaikh.github.io/trustworthy-multimodal-ai/) | [Results](docs/study/RESULTS.md) | [Protocol](docs/study/PROTOCOL.md) | [Research brief](docs/study/RESEARCH_BRIEF.md) | [Architecture](docs/architecture/system.md) | Version 0.6.0

This project builds and tests an AI system for lung cancer that does three things together:

1. **Predicts** from CT scans, radiology readings, gene expression and clinical data, even when some of them are missing.
2. **Explains** each prediction with claims that cite a patient record or a PubMed paper, and removes claims the source does not support.
3. **Knows when not to answer**, by estimating the risk that its own prediction is wrong.

The scientific question is whether the second part helps the third: **does checking a prediction against retrieved evidence make an AI better at recognising its own mistakes?**

![Overview page of the demo: drag a slider to see how many patients are answered correctly, answered wrongly, or not answered](docs/images/overview.png)

**Contents:**
[Problem](#the-problem) ·
[Questions and answers](#research-questions-and-answers) ·
[Data](#data) ·
[Workflow](#workflow-one-patient-from-start-to-finish) ·
[Models](#foundation-models) ·
[Technical details](#technical-details) ·
[Results](#results) ·
[Use the app](#use-the-app) ·
[Reproduce](#reproduce-the-study) ·
[Folders](#folder-map) ·
[Integrity](#scientific-integrity) ·
[Next steps](#open-questions-for-a-phd-project) ·
[Author](#author)

## The problem

A medical AI usually gives an answer and a confidence score. Three things can go wrong:

- **Confident mistakes.** The score can be high when the answer is wrong, most of all for the less common diagnosis.
- **Explanations without a basis.** A language model can write a fluent reason that no source supports.
- **Incomplete patients.** Real patients rarely have every test, but many models need all inputs.

A common remedy is to let the system decline when its confidence is low. Recent work shows this can fail for under-represented patients ([related work](docs/study/literature.md)).
This project tests a different remedy: look for outside evidence, check whether it agrees with the prediction, and use that to decide whether to answer.

**An example from the demo (made-up patient, Case 004).** The model predicts squamous cell carcinoma with 79% probability, which looks convincing.
The retrieved literature leans the other way, so the system answers *with caution* and says why. The invented true diagnosis is adenocarcinoma: the caution was right.
The study measures whether this happens often enough in real patients to be useful.

## Research questions and answers

Each hypothesis was tested, not assumed. Intervals are 95% confidence intervals.

| | Hypothesis | What was found | Verdict |
|---|---|---|---|
| Q1 | Combining data types captures complementary information | Cancer type: the full model beats clinical data alone by 0.109 AUROC (0.030 to 0.186). EGFR: no gain, +0.003 (-0.083 to 0.085). | Partly supported, exploratory |
| Q2 | Retrieved evidence makes predictions more reliable and easier to verify | Every claim shown cites a source that can be opened. But adding retrieval did not improve the prediction: -0.006 (-0.029 to 0.019) for cancer type. | Verifiable yes, more reliable no |
| Q3 | Prediction and retrieval uncertainty together find errors better than confidence alone | **Main test.** Change in error score (AURC, lower is better): -0.005 (-0.027 to 0.020) in 410 patients, and -0.020 (-0.087 to 0.041) in 78 patients from a third hospital. | **Not supported** |
| Q4 | Evidence-aware abstention reduces errors in rare cases | The gap between rare and common patients did not shrink. It grew by 0.059 (0.006 to 0.118). | Not supported |
| Q5 | Checking citations reduces unsupported claims | In a test with planted errors, 4 of 480 bad claims got through. People have not yet rated the claims. | Promising, needs human raters |

Q3 and Q4 are called H1 and H2 in the [protocol](docs/study/PROTOCOL.md), which was written before any model was trained.

## Data

All patient data are public and de-identified. **No patient data are stored in this repository.**

| Source | What it is | Used for |
|---|---|---|
| [NSCLC-Radiomics](https://www.cancerimagingarchive.net/collection/nsclc-radiomics/) (Lung1) | CT scans and clinical data, The Cancer Imaging Archive | development |
| [NSCLC Radiogenomics](https://www.cancerimagingarchive.net/collection/nsclc-radiogenomics/) | CT, radiologist readings, clinical data and EGFR status, The Cancer Imaging Archive | development |
| [NSCLC-Radiomics-Genomics](https://www.cancerimagingarchive.net/collection/nsclc-radiomics-genomics/) (Lung3) | CT and limited clinical data, The Cancer Imaging Archive | external test, run once |
| [GSE103584](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE103584) | RNA sequencing of Radiogenomics patients, 22,126 genes | development |
| [PubMed](https://pubmed.ncbi.nlm.nih.gov/) | 2,034 abstracts found with 7 fixed queries; 21 were left out because they may describe the same patients | evidence to cite |

### The four kinds of patient data

| Data | What the model receives | Example |
|---|---|---|
| CT scan | the 3D lung region | the whole volume, not one slice |
| Radiology reading | coded findings, written as short sentences | "Axial location: peripheral" |
| Gene expression | the 2,000 genes that vary most | RNA from the tumour |
| Clinical data | age, sex, T stage and N stage; for EGFR also smoking and pack-years | "63 years, female, T2, N0" |

### The two prediction tasks

| | Cancer type (main task) | EGFR mutation (exploratory) |
|---|---|---|
| Question | adenocarcinoma or squamous cell carcinoma? | mutant or wild type? |
| Development patients | 410 (223 and 187) | 172 (43 and 129) |
| External test | 78 (43 and 35) | none |
| Why it matters | the two types are treated differently | some drugs target this mutation |

### Who has which data

| Task and hospital | Patients | Clinical | CT | Reading | RNA |
|---|---|---|---|---|---|
| Cancer type, Lung1 | 203 | 203 | 203 | 0 | 0 |
| Cancer type, Radiogenomics | 207 | 207 | 203 | 187 | 127 |
| Cancer type, Lung3 (external) | 78 | 78 | 78 | 0 | 0 |
| EGFR, Radiogenomics | 172 | 172 | 170 | 158 | 101 |

Only 117 of the 410 patients have all four data types, so the model had to be built for missing data. A further 115 patients with large cell carcinoma, a type the model was never taught, test whether it notices something unfamiliar.
Exclusions, licences and other datasets that were considered: [datasets.md](docs/study/datasets.md).

## Workflow: one patient from start to finish

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/system-dark.svg">
  <img alt="The whole system: Four kinds of patient data go in. An answer with its sources comes out, or no answer when the risk of error is too high." src="docs/images/system-light.svg">
</picture>

| Step | What happens | Where |
|---|---|---|
| 1. Prepare | The CT is cropped to the lungs and brought to the same spacing and intensity. Scans are checked for repeats. | [`01_images`](experiments/01_images/README.md) |
| 2. Encode | Pretrained models turn the CT and the reading into numbers. | [`02_features`](experiments/02_features/README.md) |
| 3. Predict | An attention model combines the data this patient has. Five copies vote, and the probability is calibrated on separate patients. | [`03_prediction`](experiments/03_prediction/README.md) |
| 4. Retrieve | The system searches PubMed passages for each patient fact, and finds 10 similar training patients. | [`04_evidence`](experiments/04_evidence/README.md) |
| 5. Explain | A language model writes up to six short claims and cites a source for each. | [`04_evidence`](experiments/04_evidence/README.md) |
| 6. Check | Code compares patient facts exactly. A second language model tests whether each paper supports its claim. Failed claims are removed. | [`04_evidence`](experiments/04_evidence/README.md) |
| 7. Decide | Five signals give one estimated risk of error. The system answers, answers with caution, or abstains, and gives its reasons. | [`05_abstention`](experiments/05_abstention/README.md) |

**The language model never makes or changes the prediction.** The number comes from the trained model; the language model only explains it.

## Foundation models

All of these are used as published ("frozen"): none was trained further here. They run on one 16 GB GPU, on the local computer.

| Model | Job | Input | Output |
|---|---|---|---|
| **CT-FM** [`project-lighter/ct_fm_feature_extractor`](https://huggingface.co/project-lighter/ct_fm_feature_extractor) | 3D CT encoder | lung volume | 512 numbers |
| **MedCPT Article Encoder** [`ncbi/MedCPT-Article-Encoder`](https://huggingface.co/ncbi/MedCPT-Article-Encoder) | encodes readings and paper passages | text, up to 512 tokens | 768 numbers |
| **MedCPT Query Encoder** [`ncbi/MedCPT-Query-Encoder`](https://huggingface.co/ncbi/MedCPT-Query-Encoder) | encodes search questions | text, up to 64 tokens | 768 numbers |
| **Qwen3-VL-4B-Instruct** [`Qwen/Qwen3-VL-4B-Instruct`](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) | vision-language model that writes the explanation | three CT slices, patient facts, passages, the finished prediction | claims with citations, as JSON |
| **DeBERTa-v3-large NLI** [`MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli`](https://huggingface.co/MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli) | checks whether a passage supports a claim | passage and claim | probability of support, neutral, contradiction |

**Trained in this project:** the attention fusion model, the calibration, the abstention model, and all baselines.

**Compared later, not part of the tested system:**

- Images: ResNet-50, DenseNet-121, EfficientNet-B0, ViT-B/16, Swin-T, 3D ResNet-18, a 3D CNN trained from scratch and a fine-tuned ResNet-18
- Text: BioClinicalBERT, PubMedBERT and general BERT
- Reranking: [`ncbi/MedCPT-Cross-Encoder`](https://huggingface.co/ncbi/MedCPT-Cross-Encoder)

## Technical details

### Preparation

| Data | Processing |
|---|---|
| CT | lung crop with a 10 mm margin; voxels of 3 x 1 x 1 mm; -1024 to 2048 HU scaled to 0 to 1; no tumour outline is used |
| CT features | 512 CT-FM values, reduced to 32 by PCA |
| Readings | 768 MedCPT values, reduced to 16 by PCA |
| Genes | log2(x + 1), 2,000 most variable genes, z-score, reduced to 16 by PCA |
| Clinical | missing values filled with the median, then scaled |

Scaling, gene choice and PCA are fitted on training patients only, again in every fold.

### Fusion model

| Setting | Value |
|---|---|
| Architecture | each data type becomes one 32-number token; one learned query attends to the tokens with 4 heads; missing types get exactly zero weight |
| Training for missing data | each data type is hidden at random with probability 0.3 |
| Optimiser | AdamW, learning rate 0.002, weight decay 0.05, cosine schedule, 150 epochs, dropout 0.3 |
| Ensemble | 5 random seeds |
| Validation | 5-fold cross-validation repeated 5 times, split by patient; 20% of the patients outside the test fold are kept for calibration |
| Hospital shortcut | training weights make hospital and diagnosis independent |
| Comparison methods | late, early, gated, cross-attention and contrastive fusion |

### Retrieval-augmented generation (RAG)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/rag-dark.svg">
  <img alt="How it finds and uses sources (RAG): Retrieval-augmented generation: the language model writes from sources it is given, not from memory." src="docs/images/rag-light.svg">
</picture>

| Setting | Value |
|---|---|
| Passages | 10,113, each of 3 sentences, with PubMed ID and position in the text |
| Search | BM25 (exact words) and MedCPT with FAISS (meaning); the top 50 of each are merged by reciprocal rank |
| Result | best 8 passages for each fact, at most 1 per paper |
| Prompt | up to 8 patient facts and 4 passages; no random sampling, so a rerun gives the same text |
| Claim check | a literature claim stays only if the cited passage supports it with probability of at least 0.5 |

Every step, its safeguards and its tests: [rag.md](docs/architecture/rag.md).

### Uncertainty and abstention

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/uncertainty-dark.svg">
  <img alt="Four kinds of uncertainty: A model can be unsure for different reasons. The tested system uses the first two. A later comparison adds the other two." src="docs/images/uncertainty-light.svg">
</picture>

| Part | Method |
|---|---|
| Calibration | temperature scaling (tested system); isotonic regression (compared) |
| Risk of error | logistic model with five signals: confidence, disagreement between the five models, agreement of similar patients, literature support, share of claims kept |
| Plausible diagnoses | conformal prediction sets for each class, target 90% |
| Compared later | Monte Carlo dropout, entropy, mutual information, distance from the training patients, missing data, learned search reliability |
| Decision | abstain if the risk is above the threshold or both diagnoses stay plausible; answer with caution if the evidence is weak or disagrees |

### Metrics

- **Prediction:** AUROC, AUPRC, sensitivity, specificity, PPV, NPV, F1
- **Calibration:** Brier score, ECE, slope and intercept
- **Abstention:** risk-coverage curve and its area (AURC), error-detection AUROC and AUPRC, conformal coverage
- **Retrieval and claims:** hit rate, MRR, supported, contradicted and unsupported claims
- **Statistics:** paired bootstrap by patient, 2,000 draws; rare and common patients reported separately

### How leakage is prevented

- A patient is never in both training and test. Similar-patient search can find training patients only.
- Papers that may describe the same patients are left out of the search.
- Accuracy is reported **within each hospital**. Knowing only the hospital gives an AUROC of 0.78 on the pooled data, which would look like skill.
- With shuffled labels, the model falls to chance, as it should.

The full list of safeguards: [datasets.md](docs/study/datasets.md#how-leakage-is-prevented).

## Results

### Main result

**Checking the evidence did not measurably improve the decision when to answer.** This is a negative result, and it is reported as one.

| Evidence checks minus confidence alone | Patients | Change in AURC (negative = better) | 95% interval |
|---|---|---|---|
| Cancer type, development | 410 | -0.005 | -0.027 to 0.020 |
| Cancer type, external hospital, run once | 78 | -0.020 | -0.087 to 0.041 |
| EGFR, exploratory | 172 | +0.075, worse | 0.023 to 0.129 |

### Prediction accuracy

AUROC: 0.5 is guessing, 1 is perfect.

| | Lung1 | Radiogenomics | Lung3 (external) |
|---|---|---|---|
| Cancer type | 0.58 (0.49 to 0.67) | 0.91 (0.84 to 0.97) | 0.63 (0.50 to 0.75) |
| EGFR | - | 0.81 (0.72 to 0.89) | - |

Accuracy depends on which data a hospital has. Only Radiogenomics has gene expression, which alone reaches 0.97, and readings, which alone reach 0.74.

### From the simplest model to the full system

Exploratory: planned after the main result was known, on development patients only.

| Step | Cancer type, 406 patients | EGFR, 170 patients |
|---|---|---|
| B1 clinical data, logistic regression | 0.62 | 0.76 |
| B2 clinical data, boosted trees | 0.64 | 0.66 |
| B3 CT, fine-tuned ResNet-18 | 0.62 | 0.62 |
| B4 CT and clinical, CNN | 0.59 | 0.64 |
| B5 CT and clinical, gated fusion | 0.58 | 0.63 |
| B6 all data types, attention fusion | **0.73** | **0.76** |
| B7 with retrieval | 0.73 | 0.76 |

### What was learned

- **Fluent, cited explanations are not a sign of a correct prediction.** When every claim was supported, the prediction was still wrong in 24% (cancer type) and 18% (EGFR) of patients.
- **Rare cases stay the weak point.** Model confidence does not reveal errors there.
- **Heat maps did not show the reason.** For cancer type, Grad-CAM on a trained network touched the tumour no more often than on an untrained one.
- **Passage length and reranking matter.** For cancer type, 5-sentence passages pointed to the true diagnosis better than the 3-sentence ones used here (+0.109, 0.051 to 0.173). EGFR did not show this. It is the best lead for a next study.
- **Unfamiliar cancers are not recognised.** The system abstains on only 34% of patients with a type it was never taught.

### Limits

- The external test is small and has no readings or RNA.
- Claim support is checked by software. People have not yet rated it.
- "Rare" means the less common diagnosis in a hospital, not a rare disease.

All results with their intervals: [RESULTS.md](docs/study/RESULTS.md). Reports written by the code: [docs/results](docs/results/README.md).

## Use the app

### Open it

| You want | Do this |
|---|---|
| Try it now, nothing to install | open the [live demo](https://hash123shaikh.github.io/trustworthy-multimodal-ai/) |
| Run the demo on your computer | `python3 -m http.server 8600 --directory web`, then open http://127.0.0.1:8600 |
| Run the demo in Docker | `docker build -t tmai .`, then `docker run --rm -p 127.0.0.1:8600:8600 tmai demo` |
| See your own finished runs | `python experiments/07_app/export_web.py`, then `python -m tmai.app.serve` |

The demo needs no data and no GPU. Its patients are made up and its CT images are drawings; the study results it shows are real.
The app shows finished cases. It does not accept a new patient's files.

### Find your way

| Page | What you can do |
|---|---|
| **Overview** | Move the slider to let the system answer more or fewer patients. Switch between "Confidence only" and "With evidence checks" and see how little changes. |
| **Cases** | Choose cancer type or EGFR, search, and filter by decision, hospital or available data. Select a case to open it. |
| **Results** | Compare error rates, hospitals, encoders and passage settings. Open "Show the numbers" under a chart for the exact values. |
| **How it works** | See the diagrams of the system, the data, RAG and uncertainty. |

### Read a case

![Case page for a made-up patient: decision, drawn CT image and explanation with citations](docs/images/case.png)

1. **Decision:** answer, answer with caution, or no answer, always with the reasons.
2. **Model probability and estimated risk of error:** two different numbers. The system abstains when the risk passes the mark on the bar.
3. **CT:** move the slider to go through the slices.
4. **Explanation:** select a label to see its source. `P` is a patient fact and `L` is a paper from the literature.
5. **Removed claims:** open this to see what the checker rejected, and why.
6. **True diagnosis:** decide what you think first, then reveal it.

## Reproduce the study

### Requirements

Python 3.12, and a CUDA 11.8 GPU with 16 GB for the full pipeline. The study ran on a Quadro RTX 5000 with 62 GB of memory. Tests and the demo need neither a GPU nor patient data.

### Install

```bash
git clone https://github.com/hash123shaikh/trustworthy-multimodal-ai.git
cd trustworthy-multimodal-ai
uv pip install --no-deps torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu118
uv pip install --no-deps --require-hashes -r requirements/requirements.lock
export PYTHONNOUSERSITE=1 PYTHONPATH=. HF_HOME=/path/to/model_cache
```

### Get the data

1. Download the three CT collections from the links in [Data](#data), and set your folders in [`tmai/config.py`](tmai/config.py).
2. The RNA file downloads itself the first time it is needed, and its checksum is tested.
3. Download the PubMed abstracts. A later download can return newer papers than the study used:

```bash
python -c "from pathlib import Path; from tmai.retrieval.corpus import download; download(Path('external/pubmed.jsonl'))"
```

The code expects scans already converted to NIfTI, with one clinical table. That conversion is not included.

### Run

```bash
C=experiments/configs/histology.yaml                          # or egfr.yaml
python experiments/01_images/prepare_images.py --config $C    # 1. prepare the scans
python experiments/02_features/encode.py --config $C          # 2. encode them
python experiments/03_prediction/fusion.py --config $C        # 3. predict and calibrate
python experiments/04_evidence/evidence.py --config $C        # 4. retrieve, explain, check
python experiments/05_abstention/selective.py --config $C     # 5. decide when not to answer
python experiments/07_app/export_web.py                       # 7. write the files for the app
```

Stage 6 is the external test. It ran once and stays closed: a second run would no longer be an untouched test.
The app export also needs the comparison scripts of stages 3 to 5, for both tasks. Each stage README lists them in order.
Every script, input and output: [experiments](experiments/README.md). Docker and DVC: [SETUP.md](docs/study/SETUP.md).

### Test

| Command | Checks | Needs |
|---|---|---|
| `python -m pytest` | splits, leakage, metrics, fusion, claim checker, app, documentation | nothing: synthetic data |
| `docker run --rm tmai` | the same tests in a clean environment | Docker |
| `python -m tmai.smoke` | GPU, language model, search | GPU |
| `python -m pytest -m realdata` | patient counts and saved runs | the data and finished runs |

## Folder map

Every folder has its own README with its files, inputs and outputs, and links to the folders before and after it.

| Folder | What it holds |
|---|---|
| [`experiments/`](experiments/README.md) | the study, as seven numbered stages |
| &nbsp;&nbsp;&nbsp;[`01_images`](experiments/01_images/README.md) → [`02_features`](experiments/02_features/README.md) → [`03_prediction`](experiments/03_prediction/README.md) | from scans to a calibrated prediction |
| &nbsp;&nbsp;&nbsp;[`04_evidence`](experiments/04_evidence/README.md) → [`05_abstention`](experiments/05_abstention/README.md) | from evidence to the decision to answer |
| &nbsp;&nbsp;&nbsp;[`06_external_test`](experiments/06_external_test/README.md) → [`07_app`](experiments/07_app/README.md) | the closed test, and the files for the app |
| [`tmai/`](tmai/README.md) | the Python library the stages use: data, models, fusion, uncertainty, retrieval, reasoning, explainability, evaluation, app |
| [`web/`](web/README.md) | the app and its made-up demo patients |
| [`docs/`](docs/README.md) | [architecture](docs/architecture/README.md), [study documents](docs/study/README.md), [result reports](docs/results/README.md) |
| [`notebooks/`](notebooks/README.md) | a tour of the public results |
| [`tests/`](tests/README.md) | automatic checks |
| [`scripts/`](scripts/README.md), [`requirements/`](requirements/README.md) | downloads, diagrams, pinned packages |
| [`.claude/`](.claude/README.md) | agent roles and rules for continuing the work |

`cache/`, `runs/`, `external/` and `labelling/` appear when you run the study. They hold patient-level or downloaded data, so git ignores them.

## Scientific integrity

- The hypotheses and analysis plan were written before training. Every later change is dated, with its reason, in the [protocol](docs/study/PROTOCOL.md).
- The external test was run once, after the code was frozen.
- Negative and inconclusive results are kept. Analyses added later are marked exploratory.
- Generated text is never used as evidence, and no result is typed by hand into a report.
- Each run saves its settings, seed, code version and package versions.

The [research brief](docs/study/RESEARCH_BRIEF.md) gives the original aims and shows where the work differs from them. The longer plan is checked [point by point](docs/study/BLUEPRINT.md).

### Status

| Phase | Status |
|---|---|
| 1. Research design | done |
| 2. Data engineering | done |
| 3. One data type at a time | done |
| 4. Multimodal learning | done |
| 5. Retrieval-augmented reasoning | done |
| 6. Uncertainty | done |
| 7. Trust and citation checks | partly: people still need to rate the claims |
| 8. Evaluation and external test | done |
| 9. Application | done |
| 10. Larger cohort and publication | next |

## Open questions for a PhD project

1. **Which evidence helps?** Longer passages and reranking gave better support for cancer type but not for EGFR. Can a system learn which passages to trust for each question?
2. **How can rare cases be protected?** Neither confidence nor evidence found their errors. What signal would?
3. **Can calibration survive a new hospital?** It failed in one of the two development hospitals.
4. **Does it hold for outcomes over time?** Two-year locoregional failure needs follow-up, censoring and competing risks.
5. **Do people agree with the automatic claim checker?** The rating sheets are designed; clinicians are needed.

## Author

**Hasan Shaikh**  
Department of Computer Science and Engineering, Aligarh Muslim University, Aligarh, India  
Email: [hasanshaikh3198@gmail.com](mailto:hasanshaikh3198@gmail.com) | GitHub: [hash123shaikh](https://github.com/hash123shaikh)

Questions, ideas and collaboration are welcome.

## Citation and licence

To cite this work, use [CITATION.cff](CITATION.cff) or "Cite this repository" on GitHub.
The code is under the [MIT licence](LICENSE). The datasets and pretrained models have their own licences and terms.
