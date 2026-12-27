from dataclasses import fields

import pytest
from pydantic import ValidationError

from tmai.config import DataConfig, load_config
from tmai.runs import start_run
from tmai.types import (AuditInfo, Decision, Evidence, EvidenceKind, PatientSample, SourceRef, sample_key)


def test_config_rejects_unknown_field(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("task: histology\nlearning_rat: 1\n")
    with pytest.raises(ValidationError):
        load_config(p)


def test_sample_has_no_patient_id():
    assert "patient_id" not in {f.name for f in fields(PatientSample)}
    assert "patient_id" not in {f.name for f in fields(AuditInfo)}
    assert "LUNG" not in sample_key("LUNG1-999").upper() and len(sample_key("a")) == 16


def test_manifest_contents(tmp_path):
    run = start_run(DataConfig(task="egfr"), tmp_path)
    assert {"config_sha256", "git_commit", "git_dirty", "seed", "packages", "input_sha256"} <= run.manifest.keys()


def test_existing_run_dir_with_other_config_is_refused(tmp_path):
    start_run(DataConfig(task="egfr"), tmp_path)
    start_run(DataConfig(task="egfr"), tmp_path)  # same config may resume
    with pytest.raises(FileExistsError):
        start_run(DataConfig(task="histology"), tmp_path)


def test_abstain_requires_reason():
    with pytest.raises(ValueError):
        Decision(action="abstain", reasons=())


def test_evidence_id_depends_on_content_and_source():
    a = Evidence(EvidenceKind.LITERATURE, "x", SourceRef("PMID:1", "0-1", "h"))
    b = Evidence(EvidenceKind.LITERATURE, "x", SourceRef("PMID:2", "0-1", "h"))
    assert a.id != b.id and a.id.startswith("L")
