"""Free-text notes. Every name, number and date here is invented."""
from datetime import date

import numpy as np
import pytest

from tmai.data.notes import drop_duplicates, embed_sections, find_mentions, mask_identifiers, patient_vector, read_note

TEXT = """Patient name: Ada Example
MRN: 0012345
Seen by Dr. Bo Sample on 2020-03-10, phone 555 010 99 88.
History: Previous adenocarcinoma, cT2aN1M0, treated with 60 Gy on 1 Mar 2019.
Findings: No evidence of recurrence. Pleural effusion is not seen. Emphysema.
Impression: Possible metastasis, but no recurrence."""


@pytest.mark.parametrize("text, status", [("No evidence of recurrence.", "negated"), ("History of recurrence.", "past"), ("Possible recurrence.", "possible"),
                                          ("Recurrence confirmed.", "present"), ("Recurrence cannot be excluded.", "possible"), ("Recurrence was ruled out.", "negated"),
                                          ("No effusion, but recurrence in the left lobe.", "present"), ("No fever. Recurrence in 2.5 cm nodule.", "present")])
def test_similar_sentences_keep_their_different_meaning(text, status):
    assert [m.status for m in find_mentions(text) if m.concept == "recurrence"] == [status]


def test_note_is_read_with_places_kept():
    n = read_note("doc1", TEXT, date(2019, 3, 1))
    assert len(n.text) == len(TEXT) and not any(x in n.text for x in ("Ada", "Example", "0012345", "Sample", "555", "2020-03-10", "2019"))
    assert n.days == (375, 0) and n.variables == {"t_stage": 2, "n_stage": 1, "dose_gy": 60}
    assert [s.name for s in n.sections] == ["text", "history", "findings", "impression"] and n.sections[-1].end == len(TEXT)
    got = {(m.concept, m.status) for m in n.mentions}
    assert got == {("adenocarcinoma", "past"), ("recurrence", "negated"), ("pleural effusion", "negated"), ("emphysema", "present"), ("metastasis", "possible")}
    assert all(TEXT[m.start:m.end].lower().startswith(m.concept[:6].lower()) for m in n.mentions)


def test_kind_and_duplicates():
    a, b = (read_note(i, t, date(2020, 1, 1)) for i, t in (("a", "CT chest. Impression: normal."), ("b", "ct  chest.\nImpression: normal.")))
    assert a.kind == "radiology report" and [n.source for n in drop_duplicates([a, b])] == ["a"]
    assert read_note("c", "Pathology: specimen shows squamous cell carcinoma", date(2020, 1, 1)).kind == "pathology report"
    assert "03/04/2020" not in mask_identifiers("seen 03/04/2020")


def test_section_vectors_point_to_their_source():
    seen = []

    def enc(texts):
        seen.extend(texts)
        return np.eye(4)[:len(texts)]
    d = embed_sections([read_note("doc1", TEXT, date(2019, 3, 1))], enc)
    assert len(d) == 4 and set(d.source) == {"doc1"} and "recurrence: negated" in seen[2]
    assert patient_vector(d, np.eye(4)[1]).argmax() == 1 and np.allclose(patient_vector(d), .25)
