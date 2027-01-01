<p align="center"><a href="https://hash123shaikh.github.io/trustworthy-multimodal-ai/"><picture>
  <source media="(max-width: 600px)" srcset="docs/images/hero_phone.svg">
  <img src="docs/images/hero.svg" width="100%" alt="When should a medical AI say I don't know? Two lungs drawn from 410 marks, one for each patient: 263 answered correctly, 65 wrongly, and 82 where the system declined to answer.">
</picture></a></p>

# Trustworthy Multimodal Scientific AI

**A lung cancer AI that shows its sources, checks its own claims, and is allowed to stay silent.**

[Live demo](https://hash123shaikh.github.io/trustworthy-multimodal-ai/) · [Results](docs/study/RESULTS.md) · [Protocol](docs/study/PROTOCOL.md) · [Architecture](docs/architecture/system.md) · [Research brief](docs/study/RESEARCH_BRIEF.md) · Version 0.9.0

Most medical AI gives you an answer and a number. It rarely tells you why, and almost never says "I am not sure about this one."

Take Case 315: a real patient, 59 years old, with a round nodule near the edge of the right lung. The model looks at the data and says *adenocarcinoma*, 82% sure. It sounds convincing.

Then the system does something unusual: it opens the medical literature and checks whether the evidence agrees.

<p align="center"><a href="https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/case/histology-315"><picture>
  <source media="(max-width: 600px)" srcset="docs/images/case_phone.svg">
  <img src="docs/images/case.svg" width="100%" alt="Case 315, a real patient. The model: 82% sure, adenocarcinoma. The papers: not so sure, they lean slightly the other way. The answer: with caution, shown with its sources.">
</picture></a></p>

Would you trust the 82%, or the doubt? Read the evidence, make up your mind, then reveal the diagnosis. It takes a minute, in your browser.

<p align="center"><a href="https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/case/histology-315"><img src="docs/images/button.svg" width="330" alt="Would you trust the AI? Open Case 315 in the live demo"></a></p>

## From a scan to an honest answer

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/opening-dark.svg">
  <img width="100%" alt="Six steps. 1, a patient has lung cancer: Case 315. 2, the data are gathered: a real CT slice, a radiologist's reading, RNA and clinical data. 3, a model predicts adenocarcinoma, 82% sure. 4, 10,113 passages from PubMed are searched; for this case they lean slightly the other way. 5, the system answers, answers with caution, or stays silent. 6, in 410 patients: confidence only gave 264 right, 64 wrong, 82 declined; with evidence checks 263, 65 and 82. Almost no difference." src="docs/images/opening-light.svg">
</picture>

<sub>Drawings: [Servier Medical Art](https://smart.servier.com) (CC BY 3.0) and others, via [Bioicons](https://bioicons.com): [credits and changes](docs/images/drawings/README.md). CT slice: Case 315, [NSCLC Radiogenomics](web/data/README.md) (CC BY 3.0). The model was not told where the nodule is.</sub>

How does a machine learn to hesitate? Real patients rarely arrive with every test done. Of our 410, only 117 have a CT scan, a radiologist's reading, gene activity (RNA) *and* clinical data. So the model works with whatever is there.

<p align="center"><img src="docs/images/patients.svg" width="640" alt="Only 117 of 410 patients have all four kinds of data. 67 have CT, reading and clinical data; 9 have CT, RNA and clinical data; 213 have only CT and clinical data; 4 have no CT."></p>

A prediction comes first. Then the system searches 10,113 passages from PubMed, finds similar patients, and a language model writes a short explanation in which every sentence must name its source. A second model checks those sentences. In [Case 021](https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/case/histology-021), the explanation claimed that adenocarcinoma is more likely to have smooth margins. The cited paper said otherwise, so the sentence was deleted.

Only then does the system decide: answer, answer with caution, or stay silent. **The language model never makes or changes the prediction. It only explains it.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/system-dark.svg">
  <img width="100%" alt="The whole system: CT, reading, RNA and clinical data are encoded and combined into a prediction. Patient facts, similar patients and PubMed papers give evidence for a checked explanation. Five signals estimate the risk of error and lead to an answer, a cautious answer, or no answer." src="docs/images/system-light.svg">
</picture>

## Then we looked at 410 patients

For Case 315, looking for evidence gave a reason to pause. But that is one patient, and we picked the case. Does checking the evidence help an AI notice its own mistakes in general?

We let the system decline one patient in five, first using only its own confidence, then using the evidence as well.

<p align="center"><img src="docs/images/mistakes.svg" width="640" alt="Of the same 410 patients, confidence alone gave 264 right, 64 wrong and 82 declined. With evidence checks: 263 right, 65 wrong and 82 declined."></p>

**The answer was no.** All that reading did not measurably help. We then tested it on 78 patients from a separate dataset the system had never seen (Lung3, from the same centre as Lung1), once, with no second try. No clear difference there either. For a second task, predicting an EGFR mutation, it made things worse.

<p align="center"><img src="docs/images/result.svg" width="640" alt="Change in error score with evidence checks. Cancer type, 410 patients: -0.005, interval -0.027 to 0.020. Separate dataset, 78 patients: -0.020, interval -0.087 to 0.041. EGFR, 172 patients, exploratory: +0.075, interval 0.023 to 0.129."></p>

<sub>AURC measures how many mistakes remain as the system answers more patients; lower is better. An interval that crosses the middle line means no clear difference. A small benefit cannot be ruled out.</sub>

**So why did it fail?** That turned out to be the interesting part. Nearly every sentence passed the check, so the check could not tell a good prediction from a bad one. And "similar patients agree" mostly meant "this hospital usually sees this cancer". A simple rule that knew only the model's confidence and the hospital's usual diagnosis scored better than our whole evidence system.

<p align="center"><img src="docs/images/reason.svg" width="640" alt="Error score, lower is better. Confidence only 0.149, confidence and evidence checks 0.144, confidence and the usual diagnosis of the hospital 0.111. Worked out afterwards, without an interval."></p>

The lesson we would keep: **a well-sourced explanation can sit on top of a wrong answer.** When every claim was supported by its source, the cancer type was still wrong in 24% of patients, about the same as the 23% for everyone.

## Research questions and answers

We wrote down the main questions before training anything, and kept every answer, including the ones we did not hope for.

| We hoped that… | We found |
|---|---|
| **Q1.** more kinds of data give better predictions | **Partly.** Yes for cancer type: +0.109 AUROC over clinical data alone (0.030 to 0.186). No for EGFR: +0.003 (-0.083 to 0.085). |
| **Q2.** evidence makes predictions better and easier to check | **Half.** Each statement points to its source: a patient record, a paper, or the model's own run. Predictions did not improve: -0.006 (-0.029 to 0.019). |
| **Q3.** evidence helps the AI notice its mistakes | **No.** This was the main test, shown above. |
| **Q4.** it protects patients with the less common diagnosis | **No, and perhaps the reverse.** The gap to common patients grew by 0.059 (0.006 to 0.118). This is suggestive only. |
| **Q5.** checking citations stops unsupported claims | **Promising.** Only 4 of 480 planted bad claims got through. People have not yet judged it. |

<sub>Q3 and Q4 are H1 and H2 in the [protocol](docs/study/PROTOCOL.md). Q1, Q2 and Q5 were measured after the main result was known, so they are exploratory. Brackets are 95% intervals.</sub>

<p align="center"><img src="docs/images/ladder.svg" width="640" alt="Accuracy for cancer type, AUROC with 0.5 as guessing. Clinical data alone 0.62 and 0.64, CT alone 0.62, CT with clinical data 0.59 and 0.58, all four kinds of data 0.73, all four with papers 0.73."></p>

<sub>For EGFR, clinical data alone did as well as everything together: 0.76 and 0.76.</sub>

Four more things worth knowing:

- **It does not recognise the unknown.** Shown a cancer type it was never taught, it stayed silent for 34% of patients, against 27% for ordinary patients from the same hospital.
- **It was never told where the tumour is.** Two of the three datasets come with tumour outlines, so the app can show them, but the model was given the whole lungs. In a side test, a box around the tumour was no clear improvement (AUROC 0.58 against 0.49 at one hospital, 0.53 against 0.60 at the other).
- **Heat maps can fool you.** For cancer type, those of a trained network touched the tumour no more often than those of an untrained one.
- **Longer passages look like the best lead.** For cancer type, passages of five sentences pointed to the true diagnosis better than three (+0.109, 0.051 to 0.173). For EGFR they did not.

And what to hold against us: the external test is small and has no readings or RNA, claims were judged by software rather than people, and one borderline sentence, shown to 94 patients, passed that check by a hair. [All results and limits](docs/study/RESULTS.md) · [Reports written by the code](docs/results/README.md)

## Look inside

Open what interests you.

<details>
<summary><b>The data: three patient collections, gene activity and PubMed</b></summary>
<br>

All patient data are public and de-identified. No patient data are stored in this repository.

| Source | What it is | Used for |
|---|---|---|
| [NSCLC-Radiomics](https://www.cancerimagingarchive.net/collection/nsclc-radiomics/) (Lung1) | CT scans and clinical data, The Cancer Imaging Archive | development |
| [NSCLC Radiogenomics](https://www.cancerimagingarchive.net/collection/nsclc-radiogenomics/) | CT, radiologist readings, clinical data and EGFR status, The Cancer Imaging Archive | development |
| [NSCLC-Radiomics-Genomics](https://www.cancerimagingarchive.net/collection/nsclc-radiomics-genomics/) (Lung3) | CT and limited clinical data, The Cancer Imaging Archive | external test, run once |
| [GSE103584](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE103584) | RNA sequencing of Radiogenomics patients, 22,126 genes | development |
| [PubMed](https://pubmed.ncbi.nlm.nih.gov/) | 2,034 abstracts found with 7 fixed queries; 21 were left out because they may describe the same patients | evidence to cite |

| | Cancer type (main task) | EGFR mutation (exploratory) |
|---|---|---|
| Question | adenocarcinoma or squamous cell carcinoma? | mutant or wild type? |
| Development patients | 410 (223 and 187) | 172 (43 and 129) |
| External test | 78 (43 and 35) | none |
| Why it matters | the two types are treated differently | some drugs target this mutation |

| Task and hospital | Patients | Clinical | CT | Reading | RNA |
|---|---|---|---|---|---|
| Cancer type, Lung1 | 203 | 203 | 203 | 0 | 0 |
| Cancer type, Radiogenomics | 207 | 207 | 203 | 187 | 127 |
| Cancer type, Lung3 (external) | 78 | 78 | 78 | 0 | 0 |
| EGFR, Radiogenomics | 172 | 172 | 170 | 158 | 101 |

A further 115 patients with large cell carcinoma, a type the model was never taught, test whether it notices something unfamiliar. Exclusions and licences: [datasets.md](docs/study/datasets.md).

</details>

<details>
<summary><b>The foundation models: CT-FM, MedCPT, Qwen3-VL and DeBERTa</b></summary>
<br>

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

</details>

<details>
<summary><b>How a prediction is made: preparation, fusion model and training</b></summary>
<br>

### Preparation

| Data | Processing |
|---|---|
| CT | lung crop with a 10 mm margin; voxels of 3 x 1 x 1 mm; -1024 to 2048 HU scaled to 0 to 1; no tumour outline is used, because the external test has none |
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

</details>

<details>
<summary><b>How sources are found and checked (RAG)</b></summary>
<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/rag-dark.svg">
  <img width="100%" alt="Collect abstracts, cut them into passages, index them by word and by meaning. For each patient: search, merge, weigh. Then write claims and check them; unsupported claims are removed." src="docs/images/rag-light.svg">
</picture>

| Setting | Value |
|---|---|
| Passages | 10,113, each of 3 sentences, with PubMed ID and position in the text |
| Search | BM25 (exact words) and MedCPT with FAISS (meaning); the top 50 of each are merged by reciprocal rank |
| Result | best 8 passages for each fact, at most 1 per paper |
| Prompt | up to 8 patient facts and 4 passages; no random sampling, so a rerun gives the same text |
| Claim check | a literature claim stays only if the cited passage supports it with probability of at least 0.5 |

The language model also receives three CT slices, but it is told not to add facts from them. Every step and its tests: [rag.md](docs/architecture/rag.md).

</details>

<details>
<summary><b>How it decides to stay silent</b></summary>
<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/uncertainty-dark.svg">
  <img width="100%" alt="Four kinds of uncertainty: in the prediction, in the search, an unfamiliar patient, and missing data. Together they estimate the risk of error." src="docs/images/uncertainty-light.svg">
</picture>

| Part | Method |
|---|---|
| Calibration | temperature scaling (tested system); isotonic regression (compared) |
| Risk of error | logistic model with five signals: confidence, disagreement between the five models, agreement of similar patients, literature support, share of claims kept |
| Plausible diagnoses | conformal prediction sets for each class, target 90% |
| Compared later | Monte Carlo dropout, entropy, mutual information, distance from the training patients, missing data, learned search reliability |
| Decision | abstain if the risk is above the threshold or both diagnoses stay plausible; answer with caution if the evidence is weak or disagrees |

</details>

<details>
<summary><b>How well it predicts, hospital by hospital</b></summary>
<br>

AUROC: 0.5 is guessing, 1 is perfect. Brackets are 95% intervals.

| | Lung1 | Radiogenomics | Lung3 (external) |
|---|---|---|---|
| Cancer type | 0.58 (0.49 to 0.67) | 0.91 (0.84 to 0.97) | 0.63 (0.50 to 0.75) |
| EGFR | - | 0.81 (0.72 to 0.89) | - |

Accuracy depends on which data a hospital has. Only Radiogenomics has gene activity, which alone reaches 0.97 in the 127 patients who have it, and readings, which alone reach 0.74.

| Step | Cancer type, 406 patients | EGFR, 170 patients |
|---|---|---|
| B1 clinical data, logistic regression | 0.62 | 0.76 |
| B2 clinical data, boosted trees | 0.64 | 0.66 |
| B3 CT, fine-tuned ResNet-18 | 0.62 | 0.62 |
| B4 CT and clinical, CNN | 0.59 | 0.64 |
| B5 CT and clinical, gated fusion | 0.58 | 0.63 |
| B6 all data types, attention fusion | **0.73** | **0.76** |
| B7 with retrieval | 0.73 | 0.76 |

</details>

<details>
<summary><b>How we tried not to fool ourselves</b></summary>
<br>

- A patient is never in both training and test. Similar-patient search can find training patients only.
- Papers that may describe the same patients are left out of the search.
- Accuracy is reported **within each hospital**. Knowing only the hospital gives an AUROC of 0.78 on the pooled data, which would look like skill.
- With shuffled labels, the model falls to chance, as it should.
- The analysis plan was written before training, and every later change is dated. It is a commit in this project, not an independent registration.
- The external test was run once, after the code was frozen.
- CT-FM was pretrained, without labels, on public scans that probably include these collections.
- No result is typed by hand into a report. Each run saves its settings, seed and code version.

**What we measured**

- **Prediction:** AUROC, AUPRC, sensitivity, specificity, PPV, NPV, F1
- **Calibration:** Brier score, ECE, slope and intercept
- **Abstention:** risk-coverage curve and its area (AURC), error-detection AUROC and AUPRC, conformal coverage
- **Retrieval and claims:** hit rate, MRR, supported, contradicted and unsupported claims
- **Statistics:** paired bootstrap by patient, 2,000 draws; rare and common patients reported separately

The full list: [datasets.md](docs/study/datasets.md#how-leakage-is-prevented). The original aims, and where the work differs: [research brief](docs/study/RESEARCH_BRIEF.md) and [point by point](docs/study/BLUEPRINT.md).

</details>

## Try it yourself

The [live demo](https://hash123shaikh.github.io/trustworthy-multimodal-ai/) has the real patients of the study: 410 from development, 78 from the external test, and 115 with a cancer the model was never taught. Three more appear only under the EGFR question. To run it on your own computer you need Python and nothing else:

```bash
git clone https://github.com/hash123shaikh/trustworthy-multimodal-ai.git
cd trustworthy-multimodal-ai
python3 -m http.server 8600 --directory web    # then open http://127.0.0.1:8600
```

<p align="center"><a href="https://hash123shaikh.github.io/trustworthy-multimodal-ai/#/case/histology-315"><img src="docs/images/case.png" width="100%" alt="The case page in the demo: the decision with its reason, a CT scan with the tumour outlined, and tabs for the explanation, the risk signals and the true diagnosis"></a></p>

Start with **Cases**. The coloured bar is the decision and its reason. Open **Explanation and sources** and select `P4` or `L2` to see where a sentence comes from, look for claims the checker removed, and under **Scan and data** move the slider to go through the scan. The yellow line marks the tumour, where the dataset has an outline. On **Overview**, let the system answer more patients and watch the mistakes grow.

Not every kept sentence is true. The checker asks only whether the source says something similar, and Case 315 shows how a doubtful claim can get through.

The app shows finished cases. It cannot read a new patient's files.

<details>
<summary><b>Run the app in Docker, or show your own results</b></summary>
<br>

```bash
docker build -t tmai .
docker run --rm -p 127.0.0.1:8600:8600 tmai app    # the app
```

```bash
python experiments/07_app/outlines.py && python experiments/07_app/export_web.py    # after you have run the study
python3 -m http.server 8600 --directory web
```

</details>

<details>
<summary><b>Repeat the whole study</b></summary>
<br>

Python 3.12 and a CUDA 11.8 GPU with 16 GB. The study ran on a Quadro RTX 5000 with 62 GB of memory. The tests and the app need no GPU and no download.

### Install

```bash
git clone https://github.com/hash123shaikh/trustworthy-multimodal-ai.git
cd trustworthy-multimodal-ai
uv pip install --no-deps torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu118
uv pip install --no-deps --require-hashes -r requirements/requirements.lock
export PYTHONNOUSERSITE=1 PYTHONPATH=. HF_HOME=/path/to/model_cache
```

### Get the data

1. Download the three CT collections from the links in [the data section](#look-inside), and set your folders in [`tmai/config.py`](tmai/config.py).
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
python experiments/07_app/outlines.py                         # 7. tumour outlines, for display only
python experiments/07_app/export_web.py                       #    write the files for the app
```

Stage 6 is the external test. It ran once and stays closed: a second run would no longer be an untouched test.
The app export also needs the comparison scripts of stages 3 to 5, for both tasks. Each stage README lists them in order.
Every script, input and output: [experiments](experiments/README.md). Docker and DVC: [SETUP.md](docs/study/SETUP.md).

### Test

| Command | Checks | Needs |
|---|---|---|
| `python -m pytest` | splits, leakage, metrics, fusion, claim checker, app, documentation | nothing |
| `docker run --rm tmai` | the same tests in a clean environment | Docker |
| `python -m tmai.smoke` | GPU, language model, search | GPU |
| `python -m pytest -m realdata` | patient counts and saved runs | the data and finished runs |

</details>

## Find your way around

<p align="center"><img src="docs/images/strip-all.svg" width="100%" alt="The patient's journey in seven stops: scan, features, prediction, evidence, answer or not, new dataset, app"></p>

The study follows one patient through seven folders. Every folder has its own guide, and along the journey a map like this one shows where you are.

| Folder | What it holds |
|---|---|
| [`experiments/`](experiments/README.md) | the study, as seven numbered stages |
| &nbsp;&nbsp;&nbsp;[`01_images`](experiments/01_images/README.md) → [`02_features`](experiments/02_features/README.md) → [`03_prediction`](experiments/03_prediction/README.md) | from scans to a calibrated prediction |
| &nbsp;&nbsp;&nbsp;[`04_evidence`](experiments/04_evidence/README.md) → [`05_abstention`](experiments/05_abstention/README.md) | from evidence to the decision to answer |
| &nbsp;&nbsp;&nbsp;[`06_external_test`](experiments/06_external_test/README.md) → [`07_app`](experiments/07_app/README.md) | the closed test, and the files for the app |
| [`tmai/`](tmai/README.md) | the Python library the stages use: data, models, fusion, uncertainty, retrieval, reasoning, explainability, evaluation, app |
| [`web/`](web/README.md) | the app and the patients it shows |
| [`docs/`](docs/README.md) | [architecture](docs/architecture/README.md), [study documents](docs/study/README.md), [result reports](docs/results/README.md) |
| [`notebooks/`](notebooks/README.md) | a tour of the public results |
| [`tests/`](tests/README.md) | automatic checks |
| [`scripts/`](scripts/README.md), [`requirements/`](requirements/README.md) | downloads, diagrams, pinned packages |
| [`.claude/`](.claude/README.md) | agent roles and rules for continuing the work |

`cache/`, `runs/`, `external/` and `labelling/` appear when you run the study. They hold patient-level or downloaded data, so git ignores them. What comes next: [STATUS.md](docs/study/STATUS.md).

## Who made this

**Hasan Shaikh**  
Department of Computer Science and Engineering, Aligarh Muslim University, Aligarh, India  
Email: [hasanshaikh3198@gmail.com](mailto:hasanshaikh3198@gmail.com) | GitHub: [hash123shaikh](https://github.com/hash123shaikh)

If you have an idea for teaching machines better doubt, please write.

To cite this work, use [CITATION.cff](CITATION.cff) or "Cite this repository" on GitHub. The code is under the [MIT licence](LICENSE). The patient data in the app come from The Cancer Imaging Archive and keep [their own licences](web/data/README.md): two of the three collections allow non-commercial use only. Pretrained models have their own terms.
