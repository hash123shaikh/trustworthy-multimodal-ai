# Datasets, patients and leakage

Counts come from the study code. No patient-level data are in this repository.

## Sources used

| Dataset | Source | Used for | Licence and terms |
|---|---|---|---|
| NSCLC-Radiomics (Lung1) | The Cancer Imaging Archive | development; large-cell patients as the never-taught type | [CC BY-NC 3.0](https://creativecommons.org/licenses/by-nc/3.0/) |
| NSCLC Radiogenomics | The Cancer Imaging Archive | development; the only one with readings, genes and EGFR | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| NSCLC-Radiomics-Genomics (Lung3) | The Cancer Imaging Archive | external test, run once | [CC BY-NC 3.0](https://creativecommons.org/licenses/by-nc/3.0/) |
| GSE103584 | Gene Expression Omnibus | RNA for NSCLC Radiogenomics | see the GEO record |
| PubMed abstracts | NCBI | 2,034 abstracts, 21 left out | abstracts belong to their publishers; the app quotes short passages, each with a link |

The app shows patients of the three collections. Credits, citations and terms: [web/data](../../web/data/README.md).

## Sources considered, not used

| Dataset | Why it could help | Why not yet |
|---|---|---|
| TCGA-LUAD and TCGA-LUSC (GDC, TCIA, cBioPortal) | pathology reports, genes and mutations in more patients | needs a decision and new downloads; few patients have CT |
| PhysioNet (for example MIMIC) | real clinical notes | needs personal credentialed access; not a lung cancer cohort |
| PubMed Central full text | longer evidence than abstracts | abstracts were enough to test the question; licence differs per paper |
| Pathology slides, video | more data types | none of the cohorts used here includes them in this study |

## Who has which data

| Task and hospital | Patients | Clinical | CT | Reading | RNA |
|---|---|---|---|---|---|
| Histology, Lung1 | 203 | 203 | 203 | 0 | 0 |
| Histology, Radiogenomics | 207 | 207 | 203 | 187 | 127 |
| Histology, Lung3 (external) | 78 | 78 | 78 | 0 | 0 |
| Large cell (never taught) | 115 | 115 | 115 | 0 | 0 |
| EGFR, Radiogenomics | 172 | 172 | 170 | 158 | 101 |

Among the 410 development patients for histology, 117 have all four data types and 213 have only clinical data and CT.

## Outcome

| Task | 1 | 0 | Left out |
|---|---|---|---|
| Histology | adenocarcinoma: 51 Lung1, 172 Radiogenomics, 43 Lung3 | squamous: 152 Lung1, 35 Radiogenomics, 35 Lung3 | histology missing or not specified, no CT |
| EGFR | mutant: 43 | wild type: 129 | EGFR unknown, no CT |

Both are diagnoses at one point in time, so follow-up, censoring and competing risks do not arise.
They would for a time-based outcome such as two-year failure: fix the time origin, exclude patients without enough follow-up by a written rule, and treat death as a competing risk.

## How leakage is prevented

| Risk | Safeguard |
|---|---|
| Same patient in training and test | splits by patient; tested |
| Scaling, gene choice or PCA sees test patients | fitted inside each fold on training patients; tested |
| Calibration or risk model sees test patients | separate calibration patients in every fold |
| Test patient found as a "similar patient" | the search index holds training patients only; tested |
| Papers written about the same patients | 21 papers left out of the search |
| A clinical column that reveals the answer | fixed list of allowed columns; everything else is refused |
| Hospital used as a shortcut | training weights balance hospital and diagnosis; results within hospital |
| Information from after the prediction time | only data from diagnosis are allowed; survival and treatment are not inputs |
| Choices tuned on the external test | run once, after the code was frozen |
