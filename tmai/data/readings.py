"""Structured radiologist readings (AIM XML) -> findings and templated text.

The text is a fixed template over coded fields. It is not a clinical note.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

# Source label (with its spelling errors) -> name used in the text. Order = order in the text.
FIELDS = {
    "Anatomic Location": "Location",
    "Axial Location": "Axial location",
    "Nodule Attenuation": "Nodule attenuation",
    "Nodule Margins-Primary Pattern": "Primary margin pattern",
    "Nodule Margins-Secondary Pattern": "Secondary margin pattern",
    "Nodule Shape": "Shape",
    "Nodule Calcification": "Calcification",
    "Nodule Internal Features": "Internal features",
    "Nodule Associated Findings": "Associated findings",
    "Nodule Periphery": "Surrounding lung",
    "Satellite Nodules in Primary Lesion Lobe (greater than 4mm noncalcified)": "Satellite nodules in the same lobe",
    "Nodules in Non-Lesion Lobe Same Lung (greater than 4mm noncalcified)": "Nodules in another lobe of the same lung",
    "Nodules in Contralateral Lung (gretater than 4mm noncalcified)": "Nodules in the other lung",
    "Centrilobular Nodules - Diffuse (RB type nodules)": "Diffuse centrilobular nodules",
    "Lung Parencyma Features": "Lung parenchyma features",
    "Emphysema": "Emphysema",
    "Overall Emmphysema Severity": "Emphysema severity",
    "Primary Emphysema Pattern": "Primary emphysema pattern",
    "Primary Distribution": "Primary emphysema distribution",
    "Primary Emphysema Laterality": "Primary emphysema laterality",
    "Secondary Emmphysema Pattern": "Secondary emphysema pattern",
    "Secondary Emhysema Distribution": "Secondary emphysema distribution",
    "Secondary Emphysema Laterality": "Secondary emphysema laterality",
    "Fibrosis": "Fibrosis",
    "Fibrosis Type": "Fibrosis type",
    "Anatomic Fibrosis Distribution": "Fibrosis anatomic distribution",
    "Axial Fibrosis Distribution": "Fibrosis axial distribution",
}
_NO_FINDING = ("not applicable", "unable to determin")
_REWRITE = (("Solid lessOrEqual 5mm", "solid component up to 5 mm"),
            ("Solid greaterThan 5mm", "solid component over 5 mm"), ("greaterThan ", "over "))


@dataclass(frozen=True)
class Finding:
    field: str
    values: tuple[str, ...]
    code: str


@dataclass(frozen=True)
class Reading:
    patient_id: str
    findings: tuple[Finding, ...]


def _tag(e: ET.Element) -> str:
    return e.tag.rsplit("}", 1)[-1]


def _value(code: ET.Element) -> str:
    """The value is in `codeSystem` in some files and in a `displayName` child in the others."""
    v = (code.get("codeSystem") or "").strip()
    if not v:
        v = next((c.get("value", "") for c in code if _tag(c) == "displayName"), "").strip()
    for a, b in _REWRITE:
        v = v.replace(a, b)
    return v


def parse_aim(xml: bytes) -> Reading:
    root = ET.fromstring(xml)
    pid = next(c.get("value") for p in root.iter() if _tag(p) == "person" for c in p if _tag(c) == "id")
    values: dict[str, list[str]] = {}
    codes: dict[str, list[str]] = {}
    for e in root.iter():
        if _tag(e) not in ("ImagingObservationCharacteristic", "ImagingPhysicalEntity"):
            continue
        label = next((c.get("value") for c in e if _tag(c) == "label"), None)
        if label not in FIELDS:
            continue
        tc = [c for c in e if _tag(c) == "typeCode"]
        v = ", ".join(filter(None, map(_value, tc)))
        if not v or v.lower().startswith(_NO_FINDING):
            continue
        values.setdefault(FIELDS[label], []).append(v)
        codes.setdefault(FIELDS[label], []).extend(c.get("code", "") for c in tc)
    order = [f for f in FIELDS.values() if f in values]
    return Reading(pid, tuple(Finding(f, tuple(values[f]), "+".join(codes[f])) for f in order))


def render(reading: Reading) -> str:
    return " ".join(f"{f.field}: {', '.join(f.values)}." for f in reading.findings)


def load_readings(aim_zip: Path) -> dict[str, Reading]:
    """patient_id -> reading. The ID comes from inside each file, not from its name."""
    out: dict[str, Reading] = {}
    with zipfile.ZipFile(aim_zip) as z:
        for n in sorted(z.namelist()):
            if n.endswith(".xml") and "__MACOSX" not in n:
                r = parse_aim(z.read(n))
                if r.patient_id in out:
                    raise ValueError(f"two readings for one patient: {n}")
                out[r.patient_id] = r
    return out
