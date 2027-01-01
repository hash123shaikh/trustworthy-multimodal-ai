"""The web app: the public case files, the export rules and the page code."""
import json
import re
import sys
from collections import Counter

import numpy as np
import pytest

from tmai.config import ROOT
from tmai.reasoning.policy import decide

sys.path.insert(0, str(ROOT / "experiments" / "07_app"))
import outlines  # noqa: E402

DATA = ROOT / "web" / "data"
INDEX, STUDY = (json.loads((DATA / f).read_text()) for f in ("index.json", "study.json"))
CASES = {p.stem: json.loads(p.read_text()) for p in sorted((DATA / "cases").glob("*.json"))}


def test_every_patient_of_the_study_is_there():
    rows = {t: x["cases"] for t, x in INDEX["tasks"].items()}
    assert Counter(c["group"] for c in rows["histology"]) == {"development": 410, "external": 78, "untaught": 115} and len(rows["egfr"]) == 172
    assert {c["id"] for r in rows.values() for c in r} == set(CASES)
    for r in rows.values():
        assert all(CASES[c["id"]][k] == v for c in r for k, v in c.items())


def test_decisions_citations_and_quotes():
    for c in CASES.values():
        margin = c["signals"]["literature_margin"]
        d = decide(c["risk"], c["threshold"], frozenset(c["set"]), c["pred"], float("nan") if margin is None else margin, c["signals"]["supported_fraction"], c["no_explanation"])
        assert (c["action"], c["reasons"]) == (d.action, list(d.reasons)), c["id"]
        known = {e["alias"] for e in c["evidence"]} | {"MODEL"}
        assert all(x["cites"] and set(x["cites"]) <= known for x in c["claims"]) and all(e["source_ok"] for e in c["evidence"]), c["id"]
        assert (c["truth"] is None) == (c["group"] == "untaught"), c["id"]


def test_public_files_hold_no_patient_codes():
    """Neither the codes of the collections nor the hashed keys made from them."""
    files = [p for p in (ROOT / "web").rglob("*") if p.is_file()]
    assert {p.suffix for p in files} <= {".html", ".css", ".js", ".json", ".woff2", ".txt", ".webp", ".md"}
    for p in files:
        assert not re.search(r"[0-9a-f]{16}", p.name), p
        if p.suffix not in (".woff2", ".webp"):
            assert not re.search(r"\b[0-9a-f]{16}\b|LUNG1-\d|R01-\d|AMC-\d|/mnt/|/home/", p.read_text()), p


def test_scans_match_the_cases():
    from PIL import Image
    used = {c["ct"]["path"]: 28 for c in CASES.values() if c["ct"]} | {t["path"]: 1 for c in CASES.values() if c["ct"] and (t := c["ct"].get("tumour"))}
    assert set(used) == {f"scans/{p.name}" for p in (DATA / "scans").iterdir()}
    for path, slices in used.items():
        with Image.open(DATA / path) as x:
            assert x.height % slices == 0 and not x.getexif() and not {"exif", "xmp"} & set(x.info), path
    assert all((c["ct"] is not None) == ("image" in c["modalities"]) for c in CASES.values())


def test_tumour_lines_lie_inside_the_scan():
    from PIL import Image
    seen = 0
    for c in CASES.values():
        t = c["ct"] and c["ct"].get("tumour")
        if not t:
            continue
        assert c["hospital"] != "Lung3" and t["lines"][str(t["at"])], c["id"]
        with Image.open(DATA / t["path"]) as x:
            w, h = x.size
        with Image.open(DATA / c["ct"]["path"]) as x:
            assert x.size == (w, h * 28), c["id"]
        for k, lines in t["lines"].items():
            assert 0 <= int(k) < 28 and all(-0.5 <= v <= w + 0.5 for line in lines for v in line[::2]) and all(-0.5 <= v <= h + 0.5 for line in lines for v in line[1::2]), c["id"]
        seen += 1
    assert seen > 400


def test_outline_and_largest_slice():
    m = np.zeros((40, 50, 60))
    m[11, 20:30, 5:25] = 1
    z, at = outlines.shown(40, m.sum((1, 2)))
    assert len(z) == 28 and z[at] == 11 and z == sorted(z, reverse=True) and outlines.shown(40)[1] is None
    (line,) = outlines.lines(m[11])
    assert (min(line[::2]), max(line[::2]), min(line[1::2]), max(line[1::2])) == (5, 25, 20, 30)
    assert outlines.lines(m[12]) == []


def test_credits_name_every_collection():
    text = (DATA / "README.md").read_text()
    for x in ("10.7937/K9/TCIA.2017.7hs46erv", "10.7937/K9/TCIA.2015.PF0M9REI", "10.7937/K9/TCIA.2015.L4FRET6Z", "licenses/by/3.0", "licenses/by-nc/3.0", "data-usage-policies-and-restrictions"):
        assert x in text
    assert "web/data/README.md" in (ROOT / "web" / "index.html").read_text()


def test_study_totals_match_the_results_document():
    text = (ROOT / "docs" / "study" / "RESULTS.md").read_text()
    for m in STUDY["main"]:
        assert f"{m['estimate']:+.3f} | {m['low']:.3f} to {m['high']:.3f}".replace("+-", "-").lstrip("+") in text.replace("| +", "| ")
    assert "patients" not in STUDY and all(p["coverage"] % 5 == 0 for t in STUDY["curves"].values() for p in t["points"])


def test_text_is_never_inserted_as_html():
    for f in ("app.js", "charts.js"):
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(", (ROOT / "web" / f).read_text())
    assert not re.search(r'(src|href)="https?://(?!github\.com|hash123shaikh\.github\.io)', (ROOT / "web" / "index.html").read_text())  # nothing loads from outside


real = pytest.mark.skipif(not (ROOT / "runs" / "histology" / "external" / "scores.parquet").exists(), reason="no saved runs")


@real
@pytest.mark.realdata
def test_case_files_match_the_saved_runs():
    import pandas as pd
    for task, t in INDEX["tasks"].items():
        parts = [("development", pd.read_parquet(ROOT / "runs" / task / "selective" / "scores.parquet"))]
        if task == "histology":
            x = pd.read_parquet(ROOT / "runs" / task / "external" / "scores.parquet")
            parts += [("external", x[x.role == "external"]), ("untaught", x[x.role == "out_of_class"])]
        rows = [(g, r) for g, d in parts for r in d.sort_values("key").itertuples()]
        frames = {g: d.set_index("key") for g, d in parts}
        assert len(rows) == len(t["cases"])
        for (group, r), row in zip(rows, t["cases"], strict=True):
            c = CASES[row["id"]]
            assert c["group"] == group and c["pred"] == r.pred and "+".join(c["modalities"]) == r.pattern
            assert abs(c["risk"] - frames[group].at[r.key, "risk:joint"]) < 1e-4 and (group == "untaught" or c["truth"] == r.label)


@real
@pytest.mark.realdata
def test_same_as_the_streamlit_view():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "tmai/app/main.py"), default_timeout=60).run()
    keys = sorted(at.selectbox[4].options)
    for n in (1, 2, 3, 200, 410):
        at.selectbox[4].select(keys[n - 1]).run()
        c = CASES[f"histology-{n:03d}"]
        assert [m.value for m in at.metric] == [f"{c['confidence']:.0%}", f"{c['risk']:.0%}"]
        shown = at.success or at.warning or at.error
        assert {"answer": "Answer:", "partial": "Answer with caution", "abstain": "The system abstains"}[c["action"]] in shown[0].value
        text = " ".join(t.value for t in at.text)
        assert all(x["text"] in text for x in c["claims"]) and all(e["content"] in text for e in c["evidence"])


def test_diagram_images_match_the_shared_file():
    """GitHub images and the app draw the same file. Run scripts/draw_diagrams.py after a change."""
    import sys

    from tmai.config import ROOT
    sys.path.insert(0, str(ROOT / "scripts"))
    import draw_diagrams as d
    for name, svg in d.draw().items():
        assert (d.OUT / name).read_text() == svg, name
