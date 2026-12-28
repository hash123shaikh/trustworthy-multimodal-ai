"""Runs the interface on the saved development runs (needs finished experiments)."""
import pytest

from tmai.config import ROOT

pytestmark = [pytest.mark.realdata, pytest.mark.skipif(not (ROOT / "runs/histology/selective/scores.parquet").exists(), reason="no finished run")]


@pytest.mark.parametrize("decision,pattern", [("answer", "clinical+genomic+image+text"), ("abstain", "clinical+image"), ("All", "All")])
def test_cases_render(decision, pattern):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "tmai/app/main.py"), default_timeout=60).run()
    at.selectbox[2].select(pattern).run()
    at.selectbox[3].select(decision).run()
    assert not at.exception
    assert [s.value for s in at.subheader] == ["Prediction", "Evidence", "Generated explanation"]
    assert any("not evidence of correctness" in c.value for c in at.caption)
    if decision == "abstain":
        assert at.error and not at.success
