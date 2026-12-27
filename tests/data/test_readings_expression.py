import numpy as np
import pandas as pd
import pytest

from tmai.config import DataConfig
from tmai.data.expression import ExpressionTransform, fetch_expression, load_expression, verify
from tmai.data.readings import load_readings, parse_aim, render


def _char(label, values, new):
    tc = "".join(f'<typeCode code="R{i}" codeSystemName="RadLex"><iso:displayName xmlns:iso="u" value="{v}"/></typeCode>'
                 if new else f'<typeCode code="R{i}" codeSystem="{v}" codeSystemName="RadLex"/>'
                 for i, v in enumerate(values))
    return f'<ImagingObservationCharacteristic>{tc}<label value="{label}"/></ImagingObservationCharacteristic>'


def _xml(new=False, extra=""):
    body = "".join([_char("Nodule Attenuation", ["solid"], new), _char("Nodule Margins-Primary Pattern", ["spiculated"], new),
                    _char("Nodule Associated Findings", ["attachment to pleura"], new),
                    _char("Nodule Associated Findings", ["pleural retraction"], new), extra])
    return (f'<R xmlns="gme://x"><equipment><manufacturerName value="ACMECT"/></equipment><person><name value="anon"/>'
            f'<id value="R01-999"/></person><dateTime value="2014-09-03"/>{body}</R>').encode()


def test_both_formats_agree_and_render():
    a, b = parse_aim(_xml(False)), parse_aim(_xml(True))
    assert a == b and a.patient_id == "R01-999"
    text = render(a)
    assert text == ("Nodule attenuation: solid. Primary margin pattern: spiculated. "
                    "Associated findings: attachment to pleura, pleural retraction.")
    assert not any(s in text for s in ("2014", "ACMECT", "R01", "anon"))


def test_non_findings_are_dropped():
    x = _char("Secondary Emmphysema Pattern", ["not applicable"], True)
    assert parse_aim(_xml(True, x)) == parse_aim(_xml(True))


def test_checksum(tmp_path):
    p = tmp_path / "f"
    p.write_bytes(b"x")
    with pytest.raises(ValueError, match="checksum"):
        verify(p)


def test_transform_uses_training_rows_only():
    rng = np.random.default_rng(0)
    df = pd.DataFrame(rng.gamma(2, 5, (30, 40)), columns=[f"g{i}" for i in range(40)])
    df.iloc[:15, 0] = np.nan
    with pytest.raises(RuntimeError):
        ExpressionTransform().transform(df)
    a = ExpressionTransform(10).fit(df.iloc[:20])
    assert "g0" not in a.genes_
    z = a.transform(df.iloc[:20])
    assert z.shape == (20, 10) and abs(z.values.mean()) < 1e-6
    changed = df.copy()
    changed.iloc[20:] = 1e6
    b = ExpressionTransform(10).fit(changed.iloc[:20])
    assert a.genes_ == b.genes_ and a.mean_.equals(b.mean_)


@pytest.mark.realdata
def test_real_readings_and_expression():
    cfg = DataConfig(task="histology")
    ids = set(pd.read_csv(cfg.ready_dir / "clinical_harmonized.csv", low_memory=False).patient_id)
    r = load_readings(cfg.aim_zip)
    assert len(r) == 190 and set(r) <= ids and min(len(x.findings) for x in r.values()) >= 10
    e = load_expression(fetch_expression(cfg.external_dir))
    assert e.shape == (130, 22126) and set(e.index) <= ids
