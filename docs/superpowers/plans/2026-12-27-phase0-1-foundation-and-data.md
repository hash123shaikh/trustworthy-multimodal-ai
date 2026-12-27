# Phase 0-1: Foundation and Data Module Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A tested, reproducible project that turns the local NSCLC cohorts into leakage-checked multimodal patient samples.

**Architecture:** A Python package `tmai` whose modules communicate through frozen types. `tmai/data` reads `/mnt/data2/NSCLC_ready` read-only, selects features by allowlist, and writes derived files only inside this project. No model is trained in this plan.

**Tech Stack:** Python 3.12, PyTorch 2.7.1+cu118, MONAI 1.5.2, pandas, SimpleITK, pydantic, MLflow (local), pytest.

**Spec:** `docs/ARCHITECTURE.md`

## Global Constraints

- Project root `/mnt/data2/projects/trustworthy-multimodal-ai`; env `/mnt/data2/code/envs/tmai`. Nothing large on the root disk; set `HF_HOME` and `PIP_CACHE_DIR` under `/mnt/data2`.
- `PYTHONNOUSERSITE=1` for every command. Do not touch other conda envs or other users' processes.
- `torch==2.7.1+cu118` (fallback `2.6.0+cu118`), `monai==1.5.2`. GPU has no native bf16: use fp16.
- `/mnt/data2/NSCLC_ready` and the raw DICOM folders are read-only inputs.
- `patient_id`, `dataset`, `site`, dates, scanner, kernel, `stage_type`, `treatment` never reach a model input.
- Features are chosen by **allowlist**, so a new column is excluded by default.
- Real patient data never goes into tests, logs, git or any web request. Commits are local; never push.
- Real-data tests carry `@pytest.mark.realdata`; the default `pytest` run uses synthetic patients and takes under 60 s.

## Review Focus

1. **A patient with only CT** (most of Lung1 and all of Lung3): loads and batches normally, with no invented text or genes. (Task 8)
2. **A corrupt or missing CT file:** a clear error naming the file, not a silent skip that changes the sample size. (Task 6)
3. **An unseen category** such as stage `Tis` or `Tx`: becomes missing and is counted, never silently mapped. (Task 3)
4. **Re-running with changed config into an existing run directory:** refuses, instead of mixing results. (Task 2)
5. **Same config on another day:** identical splits, independent of input row order. (Task 7)

## File Map

| File | Responsibility |
|---|---|
| `pyproject.toml`, `environment.lock.txt`, `.gitignore`, `README.md` | Packaging, exact versions, setup |
| `tmai/types.py` | Shared types from spec section 4 |
| `tmai/config.py`, `tmai/runs.py` | Validated configs; run directory and manifest |
| `docs/PROTOCOL.md` | Hypotheses, tasks, strata, metrics |
| `tmai/data/cohort.py` | Labels, exclusions, clinical allowlist, strata |
| `tmai/data/readings.py` | AIM XML to findings and templated text |
| `tmai/data/expression.py` | GSE103584 loading and fold-fitted transform |
| `tmai/data/images.py` | CT preprocessing and cache |
| `tmai/data/splits.py`, `tmai/data/audit.py` | Splits; leakage and duplicate checks |
| `tmai/data/dataset.py` | Sample assembly and missing-modality batching |
| `experiments/data/histology.yaml`, `egfr.yaml` | Task configs |

---

### Task 1: Environment and repository

**Interfaces:** Produces an importable `tmai` package and `python -m tmai.smoke` (exit code 0 on success).

- [ ] Create the env with Python 3.12; install the pinned packages; write `environment.lock.txt` from `pip freeze`.
- [ ] `git init`; `.gitignore` covers `cache/`, `runs/`, `*.nii.gz`, `*.pt`, `external/`. (Do not ignore `data/`: that would hide `tmai/data/`.)
- [ ] Write `tests/test_env.py`: `torch.__version__` starts with `2.7.1`; `monai.__version__ == "1.5.2"`; no `sys.path` entry contains `.local`.
- [ ] Implement `tmai/smoke.py`: fp16 3D convolution on the GPU, a 4-bit bitsandbytes linear layer, a FAISS search. Each prints PASS or FAIL.
- [ ] Run `pytest tests/test_env.py` and `python -m tmai.smoke`. Expected: all PASS. If only bitsandbytes fails, record it in the README: Qwen3-VL-4B in fp16 does not need it.
- [ ] Commit `chore: project environment`.

### Task 2: Types, configs and run manifests

**Interfaces:** Produces
`Modality`, `PatientSample`, `AuditInfo(cohort: str, stratum: str, scanner: str | None)`, and the remaining spec section 4 types;
`load_config(path: Path) -> DataConfig`;
`start_run(cfg: DataConfig, root: Path) -> Run` with `Run.dir: Path` and `Run.finish(metrics: dict) -> None`;
`sample_key(patient_id: str) -> str` (first 16 hex digits of SHA-256 of `"tmai:" + patient_id`).

- [ ] Write failing tests:
```python
def test_config_rejects_unknown_field(tmp_path): ...        # pydantic ValidationError
def test_sample_has_no_patient_id():
    assert "patient_id" not in {f.name for f in fields(PatientSample)}
def test_manifest_contents(run):
    assert {"config_sha256", "git_commit", "git_dirty", "seed", "packages", "input_sha256"} <= run.manifest.keys()
def test_existing_run_dir_with_other_config_is_refused(tmp_path): ...   # FileExistsError
def test_abstain_requires_reason():
    with pytest.raises(ValueError): Decision(action="abstain", reasons=())
```
- [ ] Implement; `extra="forbid"` on configs. The hash is a join key, not anonymisation: say so in its docstring.
- [ ] Run tests, expect PASS. Commit `feat: types, configs, run manifests`.

### Task 3: Protocol and cohort builder

**Interfaces:** Produces
`build_cohort(clinical: pd.DataFrame, task: Literal["histology", "egfr"]) -> Cohort`;
`Cohort.table` (columns `key, cohort, role, label, stratum` + allowlisted features), `Cohort.exclusions: dict[str, int]`;
`role` is `dev`, `external` or `out_of_class`.

| | histology | egfr |
|---|---|---|
| Label 1 / 0 | adenocarcinoma / squamous | Mutant / Wildtype |
| dev | Lung1 203, Radiogenomics 207 | Radiogenomics 172 |
| external | Lung3 78 | none |
| out_of_class | large cell 115 | none |
| Clinical allowlist | age, sex, t (1-4), n (0-3) | same + smoking_status, pack_years |
| Rare strata | squamous in Radiogenomics (35); adenocarcinoma in Lung1 (51) | mutant (43) |

- [ ] Write `docs/PROTOCOL.md`: main hypothesis, the table above, metrics and baselines (spec section 5), the single locked Lung3 test, and a dated change log. Primary endpoint: difference in AURC between joint and confidence-only abstention, patient bootstrap 95% CI.
- [ ] Do the literature search for the narrowed claim (spec section 1); save queries, dates and included papers in `docs/literature.md`. Update the novelty statement if it does not survive.
- [ ] Write failing tests on synthetic rows:
```python
def test_t_substage_collapsed():        # "T2a" -> 2, "T2" -> 2
def test_unknown_stage_becomes_missing_and_counted():   # "Tis", "Tx" -> NaN; exclusions/notes count == 2
def test_forbidden_columns_absent():    # none of the Global Constraints list, nor kras/alk/recurrence/os_*
def test_unlisted_new_column_is_dropped():
def test_every_patient_is_included_or_counted():        # len(table) + sum(exclusions) == len(input)
@pytest.mark.realdata
def test_real_counts():                 # dev 203 + 207, external 78, out_of_class 115; egfr 172 with 43 positive
```
- [ ] Implement with an explicit allowlist constant per task. Do not create missing-value indicator columns.
- [ ] Run both test groups, expect PASS. Commit `feat: protocol and cohort builder`.

### Task 4: Radiologist readings

**Interfaces:** Produces `parse_aim(xml: bytes) -> Reading` with `Reading.patient_id: str`, `Reading.findings: tuple[Finding, ...]`, `Finding(field: str, values: tuple[str, ...], code: str)`; `render(reading: Reading) -> str`.

Known quirks, each pinned by a test:
- The value is in `codeSystem` in 42 files, and in another attribute or a `displayName` child in 148. Support every form.
- `R01-999v1.xml` contains the ID `R01-999`: take the ID from inside the file, not from its name.
- "not applicable" and "unable to determin..." mean no finding.

- [ ] Write failing tests: both XML forms give the same `Finding`; the ID comes from content; a field with several values keeps them all in order; dates, device names and IDs never appear in `render` output; and
```python
assert render(r) == ("Nodule attenuation: solid. Primary margin pattern: spiculated. "
                     "Associated findings: attachment to pleura, pleural retraction.")
@pytest.mark.realdata
def test_all_readings_complete():       # 190 readings, 190 unique patients in cohort, each with >= 10 findings
```
- [ ] Implement with the standard-library XML parser. Correct source spelling errors through one visible field-name table.
- [ ] Run, expect PASS. Commit `feat: radiologist readings`.

### Task 5: Gene expression

**Interfaces:** Produces `fetch_expression(dest: Path) -> Path`; `load_expression(path: Path) -> pd.DataFrame` (patients x genes); `ExpressionTransform(n_genes: int = 2000)` with `fit(df)`, `transform(df)`.

- [ ] Write failing tests: a wrong checksum raises; `transform` before `fit` raises; changing only test-fold rows leaves the fitted genes and scaling unchanged; real data has shape (130, 22126) and all IDs are in the cohort.
- [ ] Implement. Download GSE103584 to `external/`, SHA-256 `b007ec6d52c563fb6b7470628801e36ee2db4cafc7cc1b7631cf6446333be0e1`. 41% of values are NA: read the GEO record to confirm what NA means and record it. Default: drop genes with NA in over 50% of training patients, NA to 0, `log2(x+1)`, top-variance genes, z-score.
- [ ] Run, expect PASS. Commit `feat: gene expression`.

### Task 6: CT preprocessing

**Interfaces:** Produces `preprocess_ct(path: Path, cfg: ImageConfig) -> Tensor` (1, D, H, W) float32 in [0, 1]; `cached_ct(key: str, path: Path, cfg: ImageConfig, cache: Path) -> Tensor`.

- [ ] Write failing tests on synthetic volumes: the same object at 1 mm and 5 mm slice spacing has equal physical size within one voxel; a flipped orientation gives the same tensor; HU outside the window is clipped; a truncated file raises `CTReadError` containing the path; changing `cfg` changes the cache key.
- [ ] Implement with MONAI: RAS orientation, 2 mm isotropic, HU window [-1000, 400], body-foreground crop, pad or crop to a fixed size. All values come from `ImageConfig`; Phase 4 may change them to match the image encoder. The same steps apply to every cohort, with no tumour mask.
- [ ] Save a montage of 4 patients per cohort to `runs/`, and look at it for cropping and orientation errors.
- [ ] Run, expect PASS. Commit `feat: CT preprocessing`.

### Task 7: Splits and leakage audit

**Interfaces:** Produces `make_splits(cohort: Cohort, seed: int, n_folds: int = 5, n_repeats: int = 5) -> list[Fold]` with `Fold(repeat, fold, train, calib, test: frozenset[str])`; `audit(cohort, folds) -> AuditReport`; `find_near_duplicates(keys, tensors, threshold: float = 0.98) -> list[Pair]`.

- [ ] Write failing tests:
```python
def test_sets_disjoint_and_test_covers_dev_once_per_repeat():
def test_external_and_out_of_class_never_in_folds():
def test_row_order_does_not_change_splits():
def test_each_calib_set_has_every_cohort_label_pair():
def test_audit_fails_on_planted_overlap():
def test_near_duplicate_found_after_resampling_and_noise():
def test_audit_reports_modality_presence_vs_label():
```
- [ ] Implement. Stratify by cohort x label; calibration is 20% of the non-test patients. Duplicates: correlation of 32x32x32 thumbnails after body crop, plus exact file hash.
- [ ] Run the audit on Lung1 vs Lung3 and view every flagged pair. A confirmed duplicate is removed from **dev**, and logged in PROTOCOL.md. This detects the same scan, not the same person scanned twice: state that limitation.
- [ ] Run, expect PASS. Commit `feat: splits and leakage audit`.

### Task 8: Dataset assembly and Phase 1 report

**Interfaces:** Produces `MultimodalDataset(cohort, keys, sources, cfg)` returning `PatientSample`; `collate(samples) -> Batch` with `Batch.inputs`, `Batch.present: Tensor` (B, 4) bool, `Batch.label`; `ModalityDropout(p: float, seed: int)`.

- [ ] Write failing tests: a CT-only patient gives `present == [1, 0, 0, 1]` and no text or gene entry; padding for absent modalities is NaN, so using it by mistake is visible; dropout never removes the last modality; no `Batch` field holds a patient ID or cohort name; a complete synthetic run, from config to batch, works with `num_workers=2`.
- [ ] Implement. `AuditInfo` stays on the sample and is excluded from `Batch`.
- [ ] Generate `docs/phase1_report.md` from code: inclusion flow, modality availability by cohort, label counts, missing values, presence-vs-label table, duplicate results.
- [ ] Run the full suite including `-m realdata`, expect PASS. Commit `feat: multimodal dataset and phase 1 report`.

**Phase gate:** full suite passes, the report's counts match PROTOCOL.md, and no duplicate remains unresolved. Then plan Phases 2-3 (metrics and the clinical-only, site-only and presence-only baselines).
