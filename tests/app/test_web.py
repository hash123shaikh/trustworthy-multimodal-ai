"""The web app: the public demo files, the export rules and the local server."""
import json
import re
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import numpy as np
import pytest

from tmai.app.serve import Handler
from tmai.config import ROOT
from tmai.reasoning.policy import decide

sys.path.insert(0, str(ROOT / "experiments" / "07_app"))
import export_web  # noqa: E402
from demo_cases import CASES, LIT  # noqa: E402

DEMO = ROOT / "web" / "demo"
INDEX, STUDY = (json.loads((DEMO / f).read_text()) for f in ("index.json", "study.json"))
FILES = [json.loads(p.read_text()) for p in sorted((DEMO / "cases").glob("*.json"))]


def again(c):
    return decide(c["risk"], c["threshold"], frozenset(c["set"]), c["pred"], c["signals"]["literature_margin"], c["signals"]["supported_fraction"], c["no_explanation"])


def test_demo_is_made_up_and_complete():
    assert INDEX["demo"] is True and len(FILES) == len(CASES) == 6
    assert {c["action"] for c in FILES} == {"answer", "partial", "abstain"}
    assert all(c["ct"] is None or c["ct"]["kind"] == "drawing" for c in FILES) and any(c["ct"] is None for c in FILES)


def test_web_folder_holds_no_patient_data():
    files = [p for p in (ROOT / "web").rglob("*") if p.is_file()]
    assert {p.suffix for p in files if p != ROOT / "web" / "README.md"} <= {".html", ".css", ".js", ".json", ".woff2", ".txt"}  # no images, so no scans
    for p in files:
        if p.suffix != ".woff2":
            assert not re.search(r"\b[0-9a-f]{16}\b|LUNG1-\d|R01-\d|AMC-\d|/mnt/|/home/", p.read_text()), p


@pytest.mark.parametrize("c", FILES, ids=lambda c: c["id"])
def test_demo_decision_and_citations(c):
    d = again(c)
    assert (c["action"], c["reasons"]) == (d.action, list(d.reasons))
    known = {e["alias"] for e in c["evidence"]} | {"MODEL"}
    assert all(x["cites"] and set(x["cites"]) <= known for x in c["claims"]) and all(e["source_ok"] for e in c["evidence"])


def test_demo_files_match_their_definitions():
    """Rebuild the made-up patients with a stand-in for the entailment model; only knowledge claims depend on it."""
    lit = {n: {"kind": "literature", "content": q, "origin": f"PMID:{p}", "locator": "abstract:0-1", "sha256": "", "title": "t", "year": 2000} for n, (p, q) in LIT.items()}
    built = export_web.demo_cases(lit, lambda pairs: np.array([[0.9, 0.05, 0.05]] * len(pairs)), check=lambda *a: True)
    for new, old in zip(built, FILES, strict=True):
        assert all(new[k] == old[k] for k in ("id", "confidence", "risk", "set", "truth", "modalities", "ct"))
        assert [e["content"] for e in new["evidence"]] == [e["content"] for e in old["evidence"]]
    assert "Cavitation is present." in [r["text"] for r in built[1]["removed"]]


def test_study_totals_match_the_results_document():
    text = (ROOT / "docs" / "study" / "RESULTS.md").read_text()
    for m in STUDY["main"]:
        assert f"{m['estimate']:+.3f} | {m['low']:.3f} to {m['high']:.3f}".replace("+-", "-").lstrip("+") in text.replace("| +", "| ")
    assert "patients" not in STUDY and all(p["coverage"] % 5 == 0 for t in STUDY["curves"].values() for p in t["points"])


def test_text_is_never_inserted_as_html():
    for f in ("app.js", "charts.js", "drawing.js"):
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(", (ROOT / "web" / f).read_text())
    assert not re.search(r'(src|href)="https?://(?!github\.com)', (ROOT / "web" / "index.html").read_text())  # nothing loads from outside


@pytest.fixture
def server(tmp_path):
    web, data = tmp_path / "web", tmp_path / "private"
    web.mkdir(), data.mkdir()
    (web / "index.html").write_text("app"), (web / "source.json").write_text('{"base":"demo"}')
    (data / "index.json").write_text("{}"), (tmp_path / "secret.txt").write_text("secret")
    (web / "link.txt").symlink_to(tmp_path / "secret.txt")
    running = []

    def start(data_dir):
        s = ThreadingHTTPServer(("127.0.0.1", 0), type("H", (Handler,), {"web": web, "data": data_dir}))
        threading.Thread(target=s.serve_forever, daemon=True).start()
        running.append(s)

        def get(path, host=None):
            r = urllib.request.Request(f"http://127.0.0.1:{s.server_port}{path}", headers={"Host": host} if host else {})
            try:
                with urllib.request.urlopen(r, timeout=5) as f:
                    return f.status, f.read().decode()
            except urllib.error.HTTPError as e:
                return e.code, ""
        return get
    yield lambda private=True: start(data if private else None)
    for s in running:
        s.shutdown()


def test_server_stays_inside_its_folders(server):
    get = server()
    assert get("/") == (200, "app") and get("/data/index.json")[0] == 200 and json.loads(get("/source.json")[1]) == {"base": "data"}
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/data/../secret.txt", "/data/%2e%2e/secret.txt", "/link.txt", "/data/"):
        assert get(path)[0] == 404, path
    assert get("/data/index.json", host="evil.example")[0] == 403


def test_demo_server_has_no_private_data(server):
    get = server(private=False)
    assert get("/data/index.json")[0] == 404 and json.loads(get("/source.json")[1]) == {"base": "demo"}


REAL = ROOT / "runs" / "web"
real = pytest.mark.skipif(not (REAL / "index.json").exists(), reason="no private export")


@real
@pytest.mark.realdata
def test_real_export_matches_the_saved_runs():
    import pandas as pd
    for task, t in json.loads((REAL / "index.json").read_text())["tasks"].items():
        df = pd.read_parquet(ROOT / "runs" / task / "selective" / "scores.parquet").sort_values("key")
        assert len(df) == len(t["cases"])
        for (_, r), row in zip(df.iterrows(), t["cases"], strict=True):
            c = json.loads((REAL / "cases" / f"{row['id']}.json").read_text())
            assert c["pred"] == r.pred and c["truth"] == r.label and abs(c["risk"] - r["risk:joint"]) < 1e-4 and "+".join(c["modalities"]) == r.pattern
            assert c["ct"] is None or (c["ct"]["path"] == f"ct/{r.key}" and len(list((REAL / c["ct"]["path"]).glob("*.jpg"))) == c["ct"]["slices"])
            assert (c["ct"] is not None) == ("image" in r.pattern) and all(e["source_ok"] for e in c["evidence"])


@real
@pytest.mark.realdata
def test_same_as_the_streamlit_view():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "tmai/app/main.py"), default_timeout=60).run()
    keys = sorted(at.selectbox[4].options)
    for n in (1, 2, 3, 200, 410):
        at.selectbox[4].select(keys[n - 1]).run()
        c = json.loads((REAL / "cases" / f"histology-{n:03d}.json").read_text())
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
