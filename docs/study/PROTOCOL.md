# Study protocol

Written 2026-12-27, before any model was trained. Its git commit is the time stamp (local, not independently registered).
Changes after this date go in the change log with a reason.

## Main question

Abstaining on model uncertainty can fail on rare cases ([Lechuga López 2026](https://consensus.app/papers/details/w:f4eb8624-6042-44c1-943e-8a0a52bd1189/?utm_source=claude_code)).
**Does adding checks on retrieved evidence fix that, or make it worse?**

- **H1 (primary):** a joint selector (confidence + evidence signals) has lower AURC than a confidence-only selector fitted the same way.
- **H2 (key secondary, two-sided):** the joint selector changes the rare-minus-common gap in selective risk at 80% coverage.

## Tasks and patients

| | histology (primary) | egfr (exploratory) |
|---|---|---|
| Label 1 / 0 | adenocarcinoma / squamous | mutant / wild type |
| Development | Lung1 203, Radiogenomics 207 | Radiogenomics 172 (43 mutant) |
| External, tested once | Lung3 78 | none |
| Out of class | large cell 115 | none |
| Clinical inputs | age, sex, T (1-4), N (0-3) | same + smoking, pack-years |
| Rare stratum | squamous in Radiogenomics (35), adenocarcinoma in Lung1 (51) | mutant (43) |

"Rare" means the minority class within a hospital, not a rare disease.

## Resampling

5 x 5 repeated cross-validation, by patient, stratified by cohort x label. In each fold, 20% of non-test patients are for calibration
and selector fitting only. Everything fitted (scaling, gene choice, temperature, selectors, similar-case index) uses only its permitted part.
Steps that use the language model run on repeat 0 only.

## Models

- Image: frozen CT-FM features of the lung region. Text: frozen MedCPT article encoder on templated readings. Genes: 2,000 most variable, z-scored.
  Each is reduced by PCA (32 / 16 / 16 components) fitted on training patients. Clinical: median imputation and scaling, no missing indicators.
- **Primary model:** masked attention fusion, modality dropout 0.3, mean of 5 seeds. **Baseline:** late fusion (mean logit of per-modality logistic models).
- Training weights P(cohort)P(label)/P(cohort, label) make hospital and label independent, so the hospital is not a useful shortcut. Unweighted training is an ablation.
- Hyperparameters are fixed in code before the first run; none is chosen by test-fold results.

## Selectors

Each is a logistic model for "the prediction is wrong", fitted on calibration patients.

| Selector | Inputs |
|---|---|
| Confidence only (comparator) | calibrated confidence |
| **Joint (primary)** | confidence, ensemble disagreement, similar-case agreement, literature support margin, supported-claim fraction |
| Reference | disagreement only; evidence only; random |

## Endpoints

- **Primary:** AURC(joint) - AURC(confidence only), out-of-fold on development patients, repeat 0. Paired patient bootstrap, 2,000 draws, 95% CI.
  H1 is met only if the whole interval is below 0.
- **Key secondary:** CA-AURC difference; change in the rare-minus-common gap at 80% coverage; both with 95% CI.
- **Other:** AUROC, AUPRC, Brier, ECE, conformal coverage by class, claim support, counterfactual tests, all by cohort, stratum and modality pattern.
- Discrimination is reported **within cohort**. A pooled AUROC is never reported alone.
- Bootstrap intervals treat fitted models as fixed, so they understate uncertainty from retraining. This is stated with every result.

## Baselines

Clinical-only logistic regression; site only; modality presence only; each modality alone; late fusion; random abstention.

## External test

Each external patient is scored by all five repeat-0 fold pipelines (features, 5 seeds, temperature, selectors) and the results are averaged. No model is refitted.
The averaged probability gives the final prediction. Each pipeline's selector scores that pipeline's own prediction and signals. A pipeline that predicts the other class contributes 1 minus its risk. Abstention is the share of pipelines whose own risk is above the development threshold (80% coverage). One explanation is generated per patient, for the final prediction, and its supported fraction is used by all pipelines. The comparator for large-cell abstention is in-class Lung1 patients.

Lung3 and the large-cell patients are evaluated **once**, after the code and config are frozen by commit hash. Lung3 has no text, genes or age,
so it tests transfer with missing modalities, not the full system. No tuning afterwards.

## Known limits, stated in advance

- Histology mix differs by hospital, and text and genes exist only in Radiogenomics, so evidence signals may act as a hospital marker.
  Therefore H1 is also reported within each cohort.
- CT-FM was pretrained (without labels) on 148,000 public Imaging Data Commons scans, which probably include these cohorts.
- The text is templated from coded fields, not clinical notes.
- GEO does not define NA in the expression table (41% of values). The table contains no zeros and its smallest value is 0.12, so NA is read as "not detected" (0).
- Claim support and retrieval relevance are scored automatically until human labels are added; such results are marked provisional.
- EGFR: about 7 mutants per calibration set, so class-conditional conformal cannot reach alpha below 1/8.

## Change log

| Date | Change | Reason |
|---|---|---|
- 2026-12-27, before any image result: CT crop changed after viewing sample scans. It had included a positioning cushion (Lung1) and the head and neck (Lung3). Now: air inside the body only, airway cut, regions at lung height only. No labels were used.
- 2026-12-27: retrieved passages that address the model ("ignore the instructions ...") are dropped before the prompt. The verifier checks that a source says something, not that it is true.
- 2026-12-27, before any image result: crop rule revised once more and checked against the 461 available tumour outlines (used for this check only, never as model input). Tumours mostly outside the crop: 3 before, 0 after. Partly outside: 18 before, 14 after (at least 73% kept). Four Radiogenomics scans show the abdomen with under 90 mm of lung; their CT is treated as missing. No diagnosis was used.
- 2026-12-27, before the selective-prediction result was computed: the exact-match check ignores articles ("the", "a", "an"). It had rejected about 100 true location claims ("lobe of the left lung" for "lobe of left lung"), only in patients with radiologist readings. Stored replies were checked again, not regenerated.
- 2026-12-27, AFTER the first development result (commit 3d18073: joint minus confidence AURC -0.004, 95% CI -0.027 to 0.021; gap change +0.058, 0.008 to 0.118) and BEFORE the external test. An independent reviewer read the code. Changes:
  - External test: signals had been averaged before the selectors. That lowers confidence and inflates abstention (28% instead of 20% on development patients). Now scored per pipeline, as the protocol says. Comparator added for large cell. Every attempt is logged.
  - Verifier: closed gaps that accepted claims with content outside the source, an unnamed finding, or an invented reason. Stored replies are checked again, not regenerated. The development result is recomputed with these rules; both versions are reported.
  - Stage codes "PT2" and "PN2" are read as T2 and N2 (two Lung3 records).
  - Post-hoc additions, not hypotheses: a control selector that knows the hospital's usual diagnosis, the gap at other coverages, conformal coverage by hospital and class.
  - The primary hypothesis, signals, selectors and models are unchanged.
- 2026-12-28, AFTER all results including the external test were known: a second, **exploratory** set of comparisons was added, on development patients only.
  It was written down before any of it was computed. It cannot change the answer to H1 or H2, and Lung3 is not used.
  - Fusion: early, gated, cross-attention and contrastive (image-text) fusion against the registered attention fusion. Same folds, 5 seeds, same settings, no tuning.
    Measure: mean within-hospital AUROC, paired bootstrap difference, McNemar test.
  - Clinical baseline: gradient boosting beside logistic regression.
  - Calibration: none, temperature scaling, isotonic regression.
  - Uncertainty, four models: M1 none; M2 predictive (confidence, ensemble disagreement, mutual information, Monte Carlo dropout); M3 retrieval (similar-patient
    agreement, similarity and gap; literature margin, similarity, contradiction and stability; supported claims); M4 both. M5 adds distance from the training data
    and the number of missing data types. Main measure: AUROC for detecting wrong predictions, M4 minus M2, paired bootstrap. Also AUPRC, AURC and risk at 80% coverage,
    overall and for rare and common patients.
  - Search: keyword, meaning and hybrid search compared by overlap, stability and decisiveness. These are not relevance scores; relevance needs people.
  - No correction for multiple comparisons. A single interval that excludes 0 is a lead to test on new data, not a finding.
- 2026-12-28, AFTER all results were known: a third set of **exploratory** comparisons, to finish the points marked "partly" in [the blueprint](BLUEPRINT.md).
  Written down before any of it was computed. Development patients only; Lung3 is not used, not even to compute features. H1 and H2 cannot change.
  - Image encoders, frozen: CT-FM (registered) against ResNet-50, DenseNet-121, EfficientNet-B0, ViT-B/16, Swin-T (ImageNet; 16 axial slices, lung window, mean of slices)
    and 3D ResNet-18 (Kinetics video). Text encoders, frozen: MedCPT (registered) against BioClinicalBERT, PubMedBERT and general BERT.
    Each is tested alone (PCA, logistic regression, same 25 folds) and inside the registered fusion (repeat 0, 5 seeds). Also: train on one hospital, test on the other.
  - Trained CNNs, repeat 0: a small 3D CNN from scratch, the same with clinical data, and an ImageNet ResNet-18 fine-tuned on slices. Settings fixed in code before the first run, one seed, no tuning.
  - Ladder B1 to B8 on the same patients and folds. B7 adds the similar-patient vote and the literature margin to the fusion output by logistic regression on calibration patients.
    Main measure: AUROC within hospitals, B7 minus the fusion output alone. Abstention threshold: risk at 60% to 100% coverage.
  - Passages: 1, 3 (registered) or 5 sentences, abstract sections, whole abstracts (about 300 to 500 tokens); 4, 8 (registered) or 16 passages; with and without the MedCPT reranker on 50 candidates.
    Measures: (a) known-item search: 400 article titles as questions, titles hidden from the index, is the own article found (hit@1, hit@8, MRR);
    (b) does the literature margin point to the true diagnosis (AUROC within hospitals). Neither replaces human relevance labels.
  - Retrieval reliability: a logistic model learns from known-item questions whether the first passage is the right article, using similarity, gap, journal variety, paper age, keyword/meaning agreement
    and stability. Its estimate, journal variety, paper age and coverage of the patient's facts are added to M3 and M4. Main measure: error-detection AUROC, extended M4 minus M2.
  - Claims: a five-level benchmark (supported, partially supported, contradicted, unsupported, not verifiable) built from real abstracts with errors added on purpose, so the right answer is known.
  - Explanations: Grad-CAM of the fine-tuned ResNet-18 and class activation maps of CT-FM, compared with tumour outlines and with maps from an untrained classifier; exact Shapley values per data type for the fusion model
    and per variable for the clinical model.
  - No correction for multiple comparisons.
  - Set before the claim benchmark gave any result: 120 claims per level, and sentences about any lung tumour, because too few sentences named one of the two diagnoses.
